import json
import logging
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Format minimal JSON, compatible avec les collecteurs stdout."""

    def format(self, record):
        payload = {
            'timestamp': datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        request_id = getattr(record, 'request_id', None)
        if request_id:
            payload['request_id'] = str(request_id)
        if record.exc_info:
            payload['exception'] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)
