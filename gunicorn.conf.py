import os


def env_int(name, default, minimum=1):
    value = os.getenv(name)
    if not value:
        return default

    try:
        parsed = int(value)
    except ValueError:
        return default

    return max(minimum, parsed)


bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
worker_class = "gthread"

workers = env_int("WEB_CONCURRENCY", 2, minimum=1)
threads = env_int("GUNICORN_THREADS", 4, minimum=1)

timeout = env_int("GUNICORN_TIMEOUT", 30, minimum=2)
graceful_timeout = env_int("GUNICORN_GRACEFUL_TIMEOUT", 30, minimum=1)

keepalive = env_int("GUNICORN_KEEPALIVE", 5)

accesslog = "-"
errorlog = "-"
capture_output = True
