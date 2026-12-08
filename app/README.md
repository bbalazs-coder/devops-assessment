# REST API

I used Python 3.11, Flask and Gunicorn. See the [root README](../README.md#1-run-the-application-locally) for startup and test commands.

| Method | Path | Successful response |
| --- | --- | --- |
| GET | `/health` | `{"status":"ok"}` |
| GET | `/version` | `{"version":"1.0.0"}` (or the build version) |
| GET | `/env` | `{"environment":"dev"}` (or the configured environment) |
| POST | `/config` | Returns the supplied `name` and `value` strings |
| GET | `/config/{name}` | Returns the stored name and value |
| DELETE | `/config/{name}` | `{"deleted":true}` |

POST creates or replaces a value. Invalid input returns 400, missing keys return 404 and bodies larger than 16 KiB return 413. `ENVIRONMENT` defaults to `dev` and `APP_VERSION` to `1.0.0`.

I use one worker and one replica because configuration is stored in memory. Data is lost on restart. The API has no authentication and must not store real secrets.
