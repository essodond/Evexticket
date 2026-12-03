import React, { createContext, useContext, useState, useEffect } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as api from '../services/api';
import { User } from '../types';
import * as Notifications from '../services/notifications';
import { getToken, setToken, removeToken } from '../services/secureStorage';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (userData: api.RegisterData) => Promise<User>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth doit être utilisé à l\'intérieur d\'un AuthProvider');
  }
  return context;
};

async function registerForPushNotificationsAsync() {
  const { status: existingStatus } = await Notifications.getPermissionsAsync();
  let finalStatus = existingStatus;
  if (existingStatus !== 'granted') {
    const { status } = await Notifications.requestPermissionsAsync();
    finalStatus = status;
  }
  if (finalStatus !== 'granted') {
    console.warn('Permissions de notification non accordées');
    return;
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Au lancement : vérifier si un token existe et s'il est toujours valide
  useEffect(() => {
    registerForPushNotificationsAsync();

    const restoreSession = async () => {
      try {
        const token = await getToken();
        const storedUser = await AsyncStorage.getItem('user');

        if (token && storedUser) {
          // Le token existe, on essaie de valider auprès du serveur
          try {
            const freshUser = await api.getCurrentUser();
            // Token valide → on met à jour avec les données fraîches
            setUser(freshUser);
            await AsyncStorage.setItem('user', JSON.stringify(freshUser));
            console.log('✅ Session restaurée pour:', freshUser.first_name);
          } catch (error) {
            if (error instanceof api.ApiError && [401, 403].includes(error.status)) {
              await Promise.all([removeToken(), AsyncStorage.removeItem('user')]);
              setUser(null);
              console.warn('Session expirée, veuillez vous reconnecter.');
            } else {
              // Une panne réseau temporaire ne doit pas déconnecter l'utilisateur.
              console.warn('Impossible de joindre le serveur, utilisation du cache local.');
              setUser(JSON.parse(storedUser));
            }
          }
        } else {
          // Pas de token → pas connecté
          console.log('👤 Aucune session trouvée');
          setUser(null);
        }
      } catch (error) {
        console.error('Erreur lors de la restauration de session:', error);
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };

    restoreSession();
  }, []);

  const login = async (phoneOrEmail: string, pin: string) => {
    try {
      setIsLoading(true);
      // Support legacy email/password by falling back if '@' is present
      let response;
      if (phoneOrEmail.includes('@')) {
        response = await api.login({ username: phoneOrEmail, password: pin });
      } else {
        // New phone+pin flow
        response = await api.login({ username: phoneOrEmail, password: pin });
      }

      if (!response.user || !response.token) {
        throw new Error('Réponse de connexion invalide');
      }

      setUser(response.user);
      await AsyncStorage.setItem('user', JSON.stringify(response.user));
      await setToken(response.token);

      Notifications.scheduleNotificationAsync({
        content: {
          title: "Connexion réussie ! 👋",
          body: `Bienvenue ${response.user.first_name || ''} ${response.user.last_name || ''} sur Evexticket !`,
          sound: 'default',
        },
        trigger: null,
      });

      return response.user;
    } catch (error) {
      console.error('Erreur lors de la connexion:', error);
      if (error instanceof Error) {
        throw new Error(error.message);
      }
      throw new Error('Erreur lors de la connexion');
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (userData: api.RegisterData) => {
    try {
      setIsLoading(true);
      // Expecting: { first_name, last_name, phone, pin, email? }
      const payload = {
        first_name: userData.first_name,
        last_name: userData.last_name,
        phone: userData.phone,
        pin: userData.pin,
        email: userData.email || null,
      };

      const response = await api.register(payload);
      if (!response.token) {
        throw new Error('Réponse d\'inscription invalide');
      }

      const newUser = response.user;

      setUser(newUser);
      await AsyncStorage.setItem('user', JSON.stringify(newUser));
      await setToken(response.token);

      Notifications.scheduleNotificationAsync({
        content: {
          title: "Inscription réussie ! 🎉",
          body: `Bienvenue ${newUser?.first_name || ''} sur Evexticket !`,
          sound: 'default',
        },
        trigger: null,
      });

      return newUser;
    } catch (error) {
      console.error('Erreur lors de l\'inscription:', error);
      if (error instanceof Error) {
        throw new Error(error.message);
      }
      throw new Error('Erreur lors de l\'inscription');
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    try {
      setIsLoading(true);
      await api.logout();
      setUser(null);
      await AsyncStorage.removeItem('user');
      await removeToken();
    } catch (error) {
      console.error('Erreur lors de la déconnexion:', error);
      // Même en cas d'erreur, on déconnecte localement
      setUser(null);
      await AsyncStorage.removeItem('user');
      await removeToken();
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthContext.Provider value={{ user, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
