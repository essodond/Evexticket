from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers
from decimal import Decimal
import uuid
from rest_framework.authtoken.models import Token


from rest_framework import serializers
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Company, City, Trip, TripStop, Booking, Payment, Review, Notification, ScheduledTrip, BoardingZone, Siege
from .services.db_retry import run_in_transaction
from .services.safety import is_booking_suspended_for_safety
from .services.seat_inventory import (
    booking_seat_is_occupied,
    canonical_seat_number,
    occupied_booking_seat_numbers,
)
from .services.qr_tokens import build_qr_payload
import unicodedata
import re
from datetime import datetime, timedelta


def _normalize_string_for_matching(s: str) -> str:
    if s is None:
        return ''
    # remove parenthetical parts and normalize unicode (strip accents)
    try:
        raw = str(s).strip()
    except Exception:
        raw = ''
    without_paren = re.sub(r"\s*\(.*\)\s*", "", raw).strip()
    nfkd = unicodedata.normalize('NFKD', without_paren)
    no_diacritics = ''.join([c for c in nfkd if not unicodedata.combining(c)])
    return no_diacritics.lower()


def _resolve_city_id(value):
    """Try to resolve a city identifier which may be numeric id, numeric-string, exact name,
    name with parenthetical suffix, startswith or contains. Returns integer id or None."""
    from .models import City as CityModel
    # direct numeric id
    if value is None and value != 0:
        return None
    if isinstance(value, int) or (isinstance(value, str) and str(value).isdigit()):
        try:
            return int(value)
        except Exception:
            return None

    raw = str(value).strip()
    if not raw:
        return None

    # try exact case-insensitive match first
    c = CityModel.objects.filter(name__iexact=raw).first()
    if c:
        return c.id

    # normalized matching (remove diacritics and parenthetical suffixes)
    norm = _normalize_string_for_matching(raw)
    # try to find exact normalized match by scanning candidates (SQLite lacks unaccent)
    for candidate in CityModel.objects.all():
        if _normalize_string_for_matching(candidate.name) == norm:
            return candidate.id

    # startswith / contains on normalized form
    for candidate in CityModel.objects.all():
        cnorm = _normalize_string_for_matching(candidate.name)
        if cnorm.startswith(norm) or norm in cnorm:
            return candidate.id

    return None

# Serializer pour l'inscription d'utilisateur
from django.contrib.auth.hashers import make_password

class RegisterSerializer(serializers.ModelSerializer):
    # New flow: phone + pin (4 digits). Email optional.
    phone = serializers.CharField(write_only=True, required=True)
    pin = serializers.CharField(write_only=True, required=True)
    token = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'phone', 'pin', 'token')
        extra_kwargs = {
            'username': {'required': False, 'allow_blank': True},
            'email': {'required': False, 'allow_blank': True, 'allow_null': True},
        }

    def validate_phone(self, value):
        if not value:
            raise serializers.ValidationError("Le numéro de téléphone est requis.")
        # Normalize to canonical form: '228' + 8 digits (no plus, no spaces)
        digits = ''.join([c for c in str(value) if c.isdigit()])
        if digits.startswith('228') and len(digits) == 11:
            stored = digits
        elif len(digits) == 8:
            stored = '228' + digits
        else:
            raise serializers.ValidationError("Format de téléphone invalide. Utilisez 8 chiffres (ex: 90123456) ou +22890123456.")

        # Ensure uniqueness: no other profile uses this phone
        try:
            from .models import UserProfile
            if UserProfile.objects.filter(phone=stored).exists():
                raise serializers.ValidationError("Un compte associé à ce numéro existe déjà.")
        except Exception:
            # If models not available at validation time, pass and let create handle errors
            pass

        return stored

    def validate_pin(self, value):
        if not value or not str(value).isdigit() or len(str(value)) != 4:
            raise serializers.ValidationError('Le PIN doit être exactement 4 chiffres.')
        return value

    def create(self, validated_data):
        phone = validated_data.pop('phone')
        pin = validated_data.pop('pin')
        username = validated_data.get('username') or phone
        email = validated_data.get('email') or ''

        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            password=None  # use unusable password; authentication will use profile.pin
        )
        try:
            from .models import UserProfile
            profile = getattr(user, 'profile', None)
            if not profile:
                profile = UserProfile.objects.create(user=user)
            profile.phone = phone
            profile.pin = make_password(pin)
            profile.save()
        except Exception:
            pass
        token, created = Token.objects.get_or_create(user=user)
        user.token = token.key
        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer pour les utilisateurs"""
    is_company_admin = serializers.SerializerMethodField()
    is_guichet_agent = serializers.SerializerMethodField()
    phone_number = serializers.SerializerMethodField()
    company_id = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    loyalty = serializers.SerializerMethodField()

    class Meta:
        model = User
        # Exposer également les flags de rôle pour que le frontend puisse
        # décider de la redirection (is_staff => Admin Général, is_company_admin calculé côté /me/)
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'is_active', 'is_staff', 'is_superuser', 'date_joined', 'is_company_admin',
            'is_guichet_agent', 'phone_number', 'company_id', 'role', 'loyalty'
        ]
        read_only_fields = [
            'id', 'date_joined', 'is_company_admin', 'is_guichet_agent',
            'phone_number', 'company_id', 'role', 'loyalty'
        ]

    def get_is_company_admin(self, obj):
        # Vérifie si l'utilisateur est admin d'au moins une compagnie
        return obj.admin_companies.exists() or hasattr(obj, 'company_admin')

    def get_is_guichet_agent(self, obj):
        return hasattr(obj, 'agentguichet') and obj.agentguichet.actif

    def get_phone_number(self, obj):
        try:
            profile = getattr(obj, 'profile', None)
            return profile.phone if profile else None
        except Exception:
            return None

    def get_company_id(self, obj):
        company = obj.admin_companies.filter(is_active=True).first()
        if company:
            return company.id
        legacy_company = getattr(obj, 'company_admin', None)
        if legacy_company and legacy_company.is_active:
            return legacy_company.id
        agent = getattr(obj, 'agentguichet', None)
        if agent and agent.actif and agent.compagnie.is_active:
            return agent.compagnie_id
        return None

    def get_role(self, obj):
        if obj.is_superuser:
            return 'SUPER_ADMIN'
        if obj.admin_companies.exists() or hasattr(obj, 'company_admin'):
            return 'ADMIN_COMPAGNIE'
        if hasattr(obj, 'agentguichet') and obj.agentguichet.actif:
            return 'AGENT_GUICHET'
        return 'CLIENT'

    def get_loyalty(self, obj):
        from .services.loyalty import get_loyalty_summary

        return get_loyalty_summary(obj)


class CitySerializer(serializers.ModelSerializer):
    """Serializer pour les villes"""
    class Meta:
        model = City
        fields = ['id', 'name', 'region', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class CompanySerializer(serializers.ModelSerializer):
    """Serializer pour les compagnies"""
    admin_user = serializers.SerializerMethodField()
    admins = serializers.SerializerMethodField()
    # Champs write-only pour créer un administrateur lors de la création d'une compagnie
    admin_email = serializers.EmailField(write_only=True, required=False, allow_null=True)
    admin_password = serializers.CharField(write_only=True, required=False, allow_null=True)
    trips_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Company
        fields = [
            'id', 'name', 'description', 'address', 'phone', 'email', 
            'website', 'logo', 'is_active', 'created_at', 'updated_at',
            'admin_user', 'admins', 'trips_count', 'admin_email', 'admin_password',
            'commission_rate'
        ]
        read_only_fields = [
            'id', 'is_active', 'commission_rate', 'created_at', 'updated_at',
            'trips_count',
        ]

    def get_trips_count(self, obj):
        return obj.trips.count()

    def _can_view_admins(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        from .services.access import can_administer_company

        return can_administer_company(user, obj.id)

    def get_admin_user(self, obj):
        if not self._can_view_admins(obj) or not obj.admin_user:
            return None
        return UserSerializer(obj.admin_user, context=self.context).data

    def get_admins(self, obj):
        if not self._can_view_admins(obj):
            return []
        return UserSerializer(
            obj.admins.all(),
            many=True,
            context=self.context,
        ).data

    def create(self, validated_data):
        # Extraire les champs pour création d'utilisateur si fournis
        admin_email = validated_data.pop('admin_email', None)
        admin_password = validated_data.pop('admin_password', None)

        company = super().create(validated_data)

        if admin_email and admin_password:
            # Créer l'utilisateur admin pour la compagnie
            from django.contrib.auth.models import User
            from django.db import IntegrityError
            try:
                # Utiliser l'email comme username pour simplifier
                if User.objects.filter(username=admin_email).exists():
                    # Ne pas écraser l'utilisateur existant, ajouter erreur
                    raise serializers.ValidationError({'admin_email': 'Un utilisateur avec cet email existe déjà.'})

                user = User.objects.create_user(username=admin_email, email=admin_email, password=admin_password)
                # Ajouter aux administrateurs M2M
                try:
                    company.admins.add(user)
                except Exception:
                    pass
                # Si admin_user legacy non défini, l'assigner pour compatibilité
                if not company.admin_user:
                    company.admin_user = user
                    company.save()
            except IntegrityError:
                raise serializers.ValidationError({'admin_email': 'Impossible de créer l\'utilisateur admin (conflit).'})

        return company


class BoardingZoneSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source='city.name', read_only=True)

    class Meta:
        model = BoardingZone
        fields = [
            'id', 'city', 'city_name', 'trip_stop', 'name',
            'description', 'latitude', 'longitude',
        ]
        read_only_fields = ['id', 'city_name']


class TripStopSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source='city.name', read_only=True)
    boarding_zones = BoardingZoneSerializer(many=True, read_only=True)

    class Meta:
        model = TripStop
        fields = [
            'id', 'city', 'city_name', 'sequence', 'segment_price',
            'boarding_zones',
        ]


# Supprimé: StopSerializer (le modèle canonique est TripStop)


class TripSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=True)
    """Serializer pour les trajets (aligné avec models.base.Trip)"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    company_logo = serializers.URLField(source='company.logo', read_only=True, allow_null=True)
    departure_city_name = serializers.CharField(source='departure_city.name', read_only=True)
    arrival_city_name = serializers.CharField(source='arrival_city.name', read_only=True)
    bookings_count = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()
    stops = TripStopSerializer(many=True, required=False)
    departure_station = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            'id',
            'company',
            'company_name', 'company_logo', 'departure_city', 'departure_city_name', 'arrival_city', 'arrival_city_name',
            'price', 'departure_time', 'arrival_time',
            'duration', 'bus_type', 'capacity', 'is_active',
            'bookings_count', 'available_seats', 'stops', 'departure_station'
        ]
        read_only_fields = [
            'id', 'company_name', 'company_logo', 'departure_city_name', 'arrival_city_name',
            'bookings_count', 'available_seats'
        ]


    def get_bookings_count(self, obj):
        return obj.bookings.filter(status__in=['confirmed', 'pending', 'completed']).count()

    def get_available_seats(self, obj):
        confirmed_bookings = obj.bookings.filter(status__in=['confirmed', 'completed']).count()
        return obj.capacity - confirmed_bookings

    def get_departure_station(self, obj):
        """Expose une gare réelle : zone d'embarquement, puis agence géolocalisée."""
        departure_stop = (
            obj.stops.filter(city_id=obj.departure_city_id)
            .prefetch_related('boarding_zones')
            .order_by('sequence')
            .first()
        )
        if departure_stop:
            zone = (
                departure_stop.boarding_zones
                .exclude(latitude__isnull=True)
                .exclude(longitude__isnull=True)
                .first()
            )
            if zone:
                return {
                    'id': str(zone.id),
                    'name': zone.name,
                    'address': zone.description,
                    'city_name': zone.city.name,
                    'latitude': zone.latitude,
                    'longitude': zone.longitude,
                    'source': 'boarding_zone',
                }

        try:
            from guichet.models import Agence

            agency = (
                Agence.objects.filter(
                    compagnie_id=obj.company_id,
                    ville_id=obj.departure_city_id,
                    is_active=True,
                    is_deleted=False,
                )
                .exclude(latitude__isnull=True)
                .exclude(longitude__isnull=True)
                .order_by('nom')
                .first()
            )
        except (ImportError, LookupError):
            agency = None

        if not agency:
            return None

        return {
            'id': str(agency.id),
            'name': agency.nom,
            'address': agency.adresse,
            'city_name': agency.ville.name,
            'latitude': agency.latitude,
            'longitude': agency.longitude,
            'source': 'agency',
        }

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # Récupérer les arrêts associés à ce voyage et les sérialiser
        stops = instance.stops.all().order_by('sequence')
        representation['stops'] = TripStopSerializer(stops, many=True).data
        return representation


    def create(self, validated_data):
        stops_data = validated_data.pop('stops', None)
        trip = super().create(validated_data)
        # create stops if provided
        if stops_data:
            # delete any pre-existing (shouldn't exist on create) and recreate
            for idx, s in enumerate(stops_data):
                city_id = s.get('city')
                # allow either numeric id or city name from frontend
                if not city_id and city_id != 0:
                    # Rollback the trip creation by deleting it to avoid inconsistent state
                    trip.delete()
                    raise serializers.ValidationError({f'stops[{idx}].city': 'La ville de l\'arrêt est requise.'})
                resolved_city_id = _resolve_city_id(city_id)
                if not resolved_city_id:
                    trip.delete()
                    raise serializers.ValidationError({f'stops[{idx}].city': f"Ville d'arrêt invalide: {city_id}"})

                try:
                    TripStop.objects.create(
                        trip=trip,
                        city_id=resolved_city_id,
                        sequence=s.get('sequence') if s.get('sequence') is not None else idx,
                        segment_price=s.get('segment_price')
                    )
                except Exception as e:
                    trip.delete()
                    raise serializers.ValidationError({f'stops[{idx}]': f"Erreur lors de la création de l'arrêt: {e}"})
        return trip

    def update(self, instance, validated_data):
        stops_data = validated_data.pop('stops', None)
        trip = super().update(instance, validated_data)
        if stops_data is not None:
            # Simple approach: remove existing stops and recreate from provided list
            TripStop.objects.filter(trip=trip).delete()
            for idx, s in enumerate(stops_data):
                city_id = s.get('city')
                if not city_id and city_id != 0:
                    raise serializers.ValidationError({f'stops[{idx}].city': 'La ville de l\'arrêt est requise.'})

                resolved_city_id = _resolve_city_id(city_id)
                if not resolved_city_id:
                    raise serializers.ValidationError({f'stops[{idx}].city': f"Ville d'arrêt invalide: {city_id}"})

                try:
                    TripStop.objects.create(
                        trip=trip,
                        city_id=resolved_city_id,
                        sequence=s.get('sequence') if s.get('sequence') is not None else idx,
                        segment_price=s.get('segment_price')
                    )
                except Exception as e:
                    raise serializers.ValidationError({f'stops[{idx}]': f"Erreur lors de la création de l'arrêt: {e}"})
        return trip

    def validate(self, data):
        # Use .get to avoid KeyError and provide nicer errors
        dep = data.get('departure_city')
        arr = data.get('arrival_city')
        if dep is not None and arr is not None and dep == arr:
            raise serializers.ValidationError("La ville de départ et d'arrivée doivent être différentes.")

        # Validate stops if provided
        stops = data.get('stops')
        if stops is not None:
            if not isinstance(stops, list):
                raise serializers.ValidationError({'stops': 'La valeur des arrêts doit être une liste.'})
            for idx, s in enumerate(stops):
                # s is expected to be a dict with key 'city' (id)
                city_id = s.get('city') if isinstance(s, dict) else None
                if not city_id:
                    raise serializers.ValidationError({f'stops[{idx}].city': 'La ville de l\'arrêt est requise.'})
        return data


class BookingSerializer(serializers.ModelSerializer):
    """Serializer pour les réservations"""
    trip_details = TripSerializer(source='trip', read_only=True)
    passenger_full_name = serializers.SerializerMethodField()
    scheduled_trip_date = serializers.SerializerMethodField()
    qr_payload = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'trip', 'trip_details', 'scheduled_trip', 'scheduled_trip_date', 'passenger_name', 'passenger_email',
            'passenger_phone', 'seat_number', 'origin_stop', 'destination_stop', 'status', 'payment_method',
            'total_price', 'booking_date', 'user',
            'passenger_full_name', 'qr_payload'
        ]
        read_only_fields = [
            'id',
            'booking_date',
            'passenger_full_name',
            'qr_payload',
            'scheduled_trip_date',
            'trip',
            'scheduled_trip',
            'seat_number',
            'origin_stop',
            'destination_stop',
            'status',
            'payment_method',
            'total_price',
            'user',
        ]

    def get_passenger_full_name(self, obj):
        return f"{obj.passenger_name}"

    def get_scheduled_trip_date(self, obj):
        """Retourne la date du voyage programmé si disponible"""
        if obj.scheduled_trip:
            return str(obj.scheduled_trip.date)
        return None

    def get_qr_payload(self, obj):
        if obj.status != 'confirmed' or not obj.payments.filter(
            amount=obj.total_price,
            status='completed',
        ).exists():
            return None
        return build_qr_payload('booking', obj.pk)

    def validate_seat_number(self, value):
        try:
            seat_num = canonical_seat_number(value)
        except (ValueError, TypeError):
            raise serializers.ValidationError("Le numéro de siège doit être un entier valide.")

        scheduled_trip = self.instance.scheduled_trip if self.instance else None
        if scheduled_trip is None and self.initial_data.get('scheduled_trip'):
            try:
                scheduled_trip = ScheduledTrip.objects.select_related('trip').get(
                    pk=self.initial_data.get('scheduled_trip'),
                )
            except (ScheduledTrip.DoesNotExist, ValueError, TypeError):
                scheduled_trip = None

        capacity = (
            scheduled_trip.trip.capacity
            if scheduled_trip is not None
            else self.instance.trip.capacity
            if self.instance is not None
            else None
        )
        if capacity is not None and not 1 <= seat_num <= capacity:
            raise serializers.ValidationError(
                f"Le numéro de siège doit être compris entre 1 et {capacity}."
            )

        origin = self.instance.origin_stop if self.instance else None
        destination = self.instance.destination_stop if self.instance else None
        if 'origin_stop' in self.initial_data:
            try:
                origin = TripStop.objects.get(pk=self.initial_data.get('origin_stop'))
            except (TripStop.DoesNotExist, ValueError, TypeError):
                origin = None
        if 'destination_stop' in self.initial_data:
            try:
                destination = TripStop.objects.get(pk=self.initial_data.get('destination_stop'))
            except (TripStop.DoesNotExist, ValueError, TypeError):
                destination = None

        if scheduled_trip is not None:
            if booking_seat_is_occupied(
                scheduled_trip,
                seat_num,
                exclude_booking_id=self.instance.pk if self.instance else None,
                origin_stop=origin,
                destination_stop=destination,
            ) or Siege.objects.filter(
                voyage=scheduled_trip,
                numero=seat_num,
                statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
            ).exists():
                raise serializers.ValidationError("Ce siège est déjà réservé pour ce voyage.")
        return str(seat_num)

    def create(self, validated_data):
        def create_booking():
            scheduled_trip = validated_data.get('scheduled_trip')
            if scheduled_trip:
                scheduled_trip = ScheduledTrip.objects.select_for_update().select_related('trip').get(
                    pk=scheduled_trip.pk,
                )

            seat_number = canonical_seat_number(validated_data.get('seat_number'))
            if scheduled_trip and seat_number:
                if not 1 <= seat_number <= scheduled_trip.trip.capacity:
                    raise serializers.ValidationError({
                        'seat_number': f'Le siège doit être compris entre 1 et {scheduled_trip.trip.capacity}.'
                    })
                if booking_seat_is_occupied(
                    scheduled_trip,
                    seat_number,
                    origin_stop=validated_data.get('origin_stop'),
                    destination_stop=validated_data.get('destination_stop'),
                ) or Siege.objects.filter(
                    voyage=scheduled_trip,
                    numero=seat_number,
                    statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
                ).exists():
                    raise serializers.ValidationError(
                        {'seat_number': 'Ce siège vient d\'être réservé. Veuillez en choisir un autre.'}
                    )
                validated_data['seat_number'] = str(seat_number)

            booking = serializers.ModelSerializer.create(self, validated_data)

            total_price = booking.total_price
            commission_rate = Decimal(booking.trip.company.commission_rate) / Decimal('100')
            evex_commission = total_price * commission_rate
            company_revenue = total_price - evex_commission

            # Créer le paiement en statut 'pending' — sera confirmé après le vrai paiement
            Payment.objects.create(
                booking=booking,
                amount=total_price,
                payment_method=booking.payment_method,
                status='pending',
                evex_commission=evex_commission,
                company_revenue=company_revenue,
                transaction_id=str(uuid.uuid4())
            )
            return booking

        return run_in_transaction(create_booking)

class PaymentSerializer(serializers.ModelSerializer):
    """Serializer pour les paiements"""
    booking_details = BookingSerializer(source='booking', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'booking', 'booking_details', 'amount', 'payment_method',
            'status', 'transaction_id', 'evex_commission', 'company_revenue', 'payment_date'
        ]
        read_only_fields = ['id', 'payment_date', 'evex_commission', 'company_revenue']


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer pour les avis"""
    booking_details = BookingSerializer(source='booking', read_only=True)
    
    class Meta:
        model = Review
        fields = [
            'id', 'booking', 'booking_details', 'rating', 'comment',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer pour les notifications"""
    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'title', 'message', 'type',
            'is_read', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ScheduledTripSerializer(serializers.ModelSerializer):
    """Serializer unifié pour les voyages planifiés.

    Fournit :
    - `trip_info` : détails du trajet
    - `departure_city_display` / `arrival_city_display` : valeurs adaptées au contexte de recherche
    - `stops` : arrêts ordonnés du trajet
    - `available_seats` : calculé selon le segment demandé si présent dans le contexte
    - `seats` : liste de tous les sièges avec leur statut (occupé/disponible)
    """
    # Champ writeable pour permettre la création via l'ID du Trip
    trip = serializers.PrimaryKeyRelatedField(queryset=Trip.objects.all(), write_only=True, required=True)
    trip_info = TripSerializer(source='trip', read_only=True)
    departure_city_display = serializers.SerializerMethodField()
    arrival_city_display = serializers.SerializerMethodField()
    stops = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()
    seats = serializers.SerializerMethodField()
    badge = serializers.SerializerMethodField()
    booking_closed = serializers.SerializerMethodField()
    badge_label = serializers.SerializerMethodField()
    safety_blocked = serializers.SerializerMethodField()

    class Meta:
        model = ScheduledTrip
        fields = [
            'id', 'trip', 'trip_info', 'date', 'is_active', 'departure_city_display', 'arrival_city_display', 'stops', 'available_seats', 'seats',
            'badge', 'booking_closed', 'badge_label', 'safety_blocked'
        ]
        # A Trip signal pre-generates the next 14 dated departures. Creating the
        # same (trip, date) from the admin form must therefore be idempotent
        # instead of failing the default UniqueTogetherValidator.
        validators = []

    def create(self, validated_data):
        trip = validated_data['trip']
        selected_date = validated_data['date']
        is_active = validated_data.get('is_active', True)
        scheduled_trip, created = ScheduledTrip.objects.get_or_create(
            trip=trip,
            date=selected_date,
            defaults={
                'is_active': is_active,
                'available_seats': trip.capacity,
            },
        )
        if (
            not created
            and 'is_active' in validated_data
            and scheduled_trip.is_active != is_active
        ):
            scheduled_trip.is_active = is_active
            scheduled_trip.save(update_fields=['is_active'])
        return scheduled_trip

    def validate(self, attrs):
        # Keep updates protected against moving a schedule onto another
        # existing (trip, date), while allowing idempotent POST creation above.
        if self.instance is not None:
            trip = attrs.get('trip', self.instance.trip)
            if trip.pk != self.instance.trip_id:
                raise serializers.ValidationError(
                    {'trip': 'Le trajet associé à un voyage programmé ne peut pas être remplacé.'}
                )
            selected_date = attrs.get('date', self.instance.date)
            if ScheduledTrip.objects.filter(
                trip=trip,
                date=selected_date,
            ).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError(
                    {'date': 'Un voyage est déjà programmé pour ce trajet à cette date.'}
                )
        return attrs

    def _is_safety_blocked(self, obj):
        cache_name = '_evex_safety_blocked'
        if not hasattr(obj, cache_name):
            setattr(obj, cache_name, is_booking_suspended_for_safety(obj))
        return getattr(obj, cache_name)

    def _get_departure_datetime(self, obj):
        departure_datetime = datetime.combine(obj.date, obj.trip.departure_time)
        if timezone.is_naive(departure_datetime):
            departure_datetime = timezone.make_aware(
                departure_datetime,
                timezone.get_current_timezone()
            )
        return departure_datetime

    def _get_badge_value(self, obj):
        if self._is_safety_blocked(obj):
            return 'safety_suspended'
        available_seats = self.get_available_seats(obj)
        now = timezone.now()
        departure_datetime = self._get_departure_datetime(obj)

        if available_seats == 0:
            return 'full'
        if now + timedelta(hours=1) < departure_datetime < now + timedelta(hours=3):
            return 'departure_imminent'
        if 0 < available_seats <= 3:
            return 'last_seats'
        return None

    def get_departure_city_display(self, obj):
        request = self.context.get('request')
        if request:
            departure_city_id = request.query_params.get('departure_city')
            if departure_city_id:
                for stop in obj.trip.stops.all().order_by('sequence'):
                    if str(stop.city.id) == departure_city_id:
                        return stop.city.name
        return obj.trip.departure_city.name

    def get_arrival_city_display(self, obj):
        request = self.context.get('request')
        if request:
            arrival_city_id = request.query_params.get('arrival_city')
            if arrival_city_id:
                for stop in obj.trip.stops.all().order_by('sequence'):
                    if str(stop.city.id) == arrival_city_id:
                        return stop.city.name
        return obj.trip.arrival_city.name

    def get_stops(self, obj):
        # Retourne les arrêts du trajet triés par séquence
        return TripStopSerializer(obj.trip.stops.all().order_by('sequence'), many=True).data

    def get_available_seats(self, obj):
        if self._is_safety_blocked(obj):
            return 0
        full_trip_seats = {
            int(number)
            for number in Siege.objects.filter(
                voyage=obj,
                statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
            ).values_list('numero', flat=True)
            if 1 <= int(number) <= obj.trip.capacity
        }
        booked_seats = occupied_booking_seat_numbers(obj)
        request = self.context.get('request')
        if request:
            departure_city_id = request.query_params.get('departure_city')
            arrival_city_id = request.query_params.get('arrival_city')

            if departure_city_id and arrival_city_id:
                # Convertir les IDs en entiers
                try:
                    departure_city_id = int(departure_city_id)
                    arrival_city_id = int(arrival_city_id)
                except ValueError:
                    return max(obj.trip.capacity - len(booked_seats | full_trip_seats), 0)

                # Trouver les objets TripStop pour les villes de départ et d'arrivée du segment
                departure_stop = obj.trip.stops.filter(city__id=departure_city_id).first()
                arrival_stop = obj.trip.stops.filter(city__id=arrival_city_id).first()

                if departure_stop and arrival_stop:
                    occupied_seats = full_trip_seats | occupied_booking_seat_numbers(
                        obj,
                        origin_stop=departure_stop,
                        destination_stop=arrival_stop,
                    )
                    return max(obj.trip.capacity - len(occupied_seats), 0)

            return max(obj.trip.capacity - len(booked_seats | full_trip_seats), 0)
        return max(obj.trip.capacity - len(booked_seats | full_trip_seats), 0)

    def get_seats(self, obj):
        """
        Retourne la liste de tous les sièges avec leur statut.
        - id: format "seat-{seat_number}"
        - status: 'available' ou 'occupied'
        - number: numéro du siège (1 à capacity)
        """
        booked_seats = occupied_booking_seat_numbers(obj)
        booked_seats.update(
            int(number)
            for number in Siege.objects.filter(
                voyage=obj,
                statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
            ).values_list('numero', flat=True)
            if 1 <= int(number) <= obj.trip.capacity
        )

        # Créer la liste de tous les sièges
        seats = []
        for seat_number in range(1, obj.trip.capacity + 1):
            seat_id = f"seat-{seat_number}"
            status = 'occupied' if seat_number in booked_seats else 'available'
            seats.append({
                'id': seat_id,
                'status': status,
                'number': seat_number
            })

        return seats

    def get_badge(self, obj):
        return self._get_badge_value(obj)

    def get_booking_closed(self, obj):
        if self._is_safety_blocked(obj):
            return True
        departure_datetime = self._get_departure_datetime(obj)
        return departure_datetime < timezone.now() + timedelta(hours=1)

    def get_safety_blocked(self, obj):
        return self._is_safety_blocked(obj)

    def get_badge_label(self, obj):
        badge = self._get_badge_value(obj)
        labels = {
            'safety_suspended': 'Réservations suspendues — incident sécurité',
            'departure_imminent': 'Départ imminent',
            'last_seats': 'Dernières places',
            'full': 'Complet',
        }
        return labels.get(badge)


class BookingCreateSerializer(serializers.ModelSerializer):
    """
    Serializer pour la création de réservations.
    Permet de spécifier le ScheduledTrip par son ID.
    """
    scheduled_trip = serializers.PrimaryKeyRelatedField(queryset=ScheduledTrip.objects.all(), write_only=True)
    trip = serializers.SerializerMethodField(read_only=True) # Pour afficher le trip après création

    class Meta:
        model = Booking
        fields = [
            'id', 'scheduled_trip', 'trip', 'passenger_name', 'passenger_email',
            'passenger_phone', 'seat_number', 'origin_stop', 'destination_stop',
            'total_price', 'user'
        ]
        read_only_fields = ['id', 'trip','total_price']

    def get_trip(self, obj):
        return obj.trip.id # Retourne l'ID du trip associé

    def validate(self, data):
        scheduled_trip = data.get('scheduled_trip')
        seat_number = data.get('seat_number')
        origin_stop = data.get('origin_stop')
        destination_stop = data.get('destination_stop')

        if not scheduled_trip:
            raise serializers.ValidationError("Le voyage planifié (scheduled_trip) est requis.")

        if is_booking_suspended_for_safety(scheduled_trip):
            raise serializers.ValidationError({
                'scheduled_trip': 'Les réservations sont suspendues : un incident de sécurité grave est en cours sur ce voyage.'
            })
        
        try:
            seat_number = canonical_seat_number(seat_number)
        except (TypeError, ValueError):
            raise serializers.ValidationError({
                'seat_number': 'Le numéro de siège doit être un entier valide.'
            })
        if not 1 <= seat_number <= scheduled_trip.trip.capacity:
            raise serializers.ValidationError({
                'seat_number': (
                    f'Le numéro de siège doit être compris entre 1 et '
                    f'{scheduled_trip.trip.capacity}.'
                )
            })
        data['seat_number'] = str(seat_number)

        if booking_seat_is_occupied(
            scheduled_trip,
            seat_number,
            origin_stop=origin_stop,
            destination_stop=destination_stop,
        ) or Siege.objects.filter(
            voyage=scheduled_trip,
            numero=seat_number,
            statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
        ).exists():
            raise serializers.ValidationError({
                'seat_number': f'Le siège {seat_number} est déjà réservé pour ce voyage.'
            })

        # Vérifier si le voyage programmé a des places disponibles
        if scheduled_trip.available_seats <= 0:
            raise serializers.ValidationError("Aucune place disponible pour ce voyage.")

        # Calculer le prix total en fonction du segment si spécifié
        if origin_stop and destination_stop:
            try:
                origin_stop_obj = TripStop.objects.get(id=origin_stop.id, trip=scheduled_trip.trip)
                destination_stop_obj = TripStop.objects.get(id=destination_stop.id, trip=scheduled_trip.trip)
            except TripStop.DoesNotExist:
                raise serializers.ValidationError("Les arrêts d'origine ou de destination spécifiés ne sont pas valides pour ce voyage.")

            # Récupérer tous les arrêts entre l'origine et la destination (inclus)
            segment_stops = scheduled_trip.trip.stops.filter(
                sequence__gte=origin_stop_obj.sequence,
                sequence__lte=destination_stop_obj.sequence
            ).order_by('sequence')

            if not segment_stops.exists() or segment_stops.first() != origin_stop_obj or segment_stops.last() != destination_stop_obj:
                raise serializers.ValidationError("Le segment de voyage spécifié est invalide.")

            total_price = Decimal(0)
            # Additionner les prix des segments intermédiaires
            for i in range(len(segment_stops) - 1):
                current_stop = segment_stops[i]
                next_stop = segment_stops[i+1]
                # Le prix du segment est stocké sur l'arrêt de départ de ce segment
                total_price += current_stop.segment_price
            data['total_price'] = total_price
        else:
            # Si pas de segment, utiliser le prix total du voyage
            data['total_price'] = scheduled_trip.trip.price

        data['trip'] = scheduled_trip.trip # Associer le trip réel
        return data

    def create(self, validated_data):
        scheduled_trip_value = validated_data.pop('scheduled_trip')

        def create_booking():
            scheduled_trip = ScheduledTrip.objects.select_for_update().select_related('trip').get(
                pk=scheduled_trip_value.pk
            )
            if is_booking_suspended_for_safety(scheduled_trip):
                raise serializers.ValidationError({
                    'scheduled_trip': 'Les réservations sont suspendues : un incident de sécurité grave est en cours sur ce voyage.'
                })
            try:
                seat_number = canonical_seat_number(validated_data.get('seat_number'))
            except (TypeError, ValueError):
                raise serializers.ValidationError({
                    'seat_number': 'Le numéro de siège doit être un entier valide.'
                })
            if not 1 <= seat_number <= scheduled_trip.trip.capacity:
                raise serializers.ValidationError({
                    'seat_number': (
                        f'Le numéro de siège doit être compris entre 1 et '
                        f'{scheduled_trip.trip.capacity}.'
                    )
                })
            if booking_seat_is_occupied(
                scheduled_trip,
                seat_number,
                origin_stop=validated_data.get('origin_stop'),
                destination_stop=validated_data.get('destination_stop'),
            ) or Siege.objects.filter(
                voyage=scheduled_trip,
                numero=seat_number,
                statut__in=[Siege.STATUT_RESERVE_TEMP, Siege.STATUT_OCCUPE],
            ).exists():
                raise serializers.ValidationError({
                    'seat_number': f'Le siège {seat_number} est déjà réservé pour ce voyage.'
                })
            validated_data['seat_number'] = str(seat_number)
            validated_data['trip'] = scheduled_trip.trip
            validated_data['scheduled_trip'] = scheduled_trip
            validated_data['status'] = 'pending'
            # Assigner l'utilisateur connecté à la réservation
            # (pour pouvoir retrouver ses réservations avec GET /bookings/)
            validated_data['user'] = self.context['request'].user

            booking = serializers.ModelSerializer.create(self, validated_data)
            scheduled_trip.refresh_from_db(fields=['available_seats'])
            return booking

        return run_in_transaction(create_booking)


class CompanyStatsSerializer(serializers.Serializer):
    scheduled_trips = serializers.IntegerField()
    total_bookings = serializers.IntegerField()
    mobile_bookings = serializers.IntegerField()
    guichet_sales = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    mobile_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    guichet_revenue = serializers.DecimalField(max_digits=10, decimal_places=2)
    average_occupancy = serializers.FloatField()
    active_clients = serializers.IntegerField()
    agency_performance = serializers.ListField(child=serializers.DictField(), required=False)
    sales_analytics = serializers.ListField(child=serializers.DictField(), required=False)
    recent_guichet_sales = serializers.ListField(child=serializers.DictField(), required=False)

class DashboardStatsSerializer(serializers.Serializer):
    total_bookings = serializers.IntegerField()
    bookings_this_week = serializers.IntegerField()
    bookings_this_month = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    revenue_this_week = serializers.DecimalField(max_digits=12, decimal_places=2)
    revenue_this_month = serializers.DecimalField(max_digits=12, decimal_places=2)
    active_trips = serializers.IntegerField()
    active_companies = serializers.IntegerField()
    total_users = serializers.IntegerField()
    monthly_bookings = serializers.ListField(child=serializers.DictField(), required=False)
    monthly_revenue = serializers.ListField(child=serializers.DictField(), required=False)
    booking_status_counts = serializers.DictField(child=serializers.IntegerField(), required=False)
    top_companies = serializers.ListField(child=serializers.DictField(), required=False)

class TripSearchSerializer(serializers.Serializer):
    departure_city = serializers.CharField(required=True)
    arrival_city = serializers.CharField(required=True)
    travel_date = serializers.DateField(required=True)
    passengers = serializers.IntegerField(required=False, min_value=1, default=1)
    company = serializers.IntegerField(required=False)
    min_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    max_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    departure_time_after = serializers.TimeField(required=False)
    departure_time_before = serializers.TimeField(required=False)

    def validate(self, data):
        departure_city = data.get('departure_city')
        arrival_city = data.get('arrival_city')

        if departure_city and arrival_city and departure_city == arrival_city:
            raise serializers.ValidationError("La ville de départ et d'arrivée ne peuvent pas être identiques.")

        return data
