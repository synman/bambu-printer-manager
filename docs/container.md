# bambu-printer-manager Client Container
This container is a Material UI / React application for monitoring and administering Bambu Lab printers.  It runs on an `Alpine Linux` image with `NGINX` working as a reverse proxy for the frontend, backend, and camera stream.

The frontend is written in `nodejs` and uses the `React Material UI` library for producing a content rich user experience.  The backend is written in `Python` and uses `Flask` + `Flask-SocketIO`, served by `gunicorn` (`gthread` worker class — plain WSGI servers such as waitress do not support the WebSocket upgrade Socket.IO needs), together with a [custom python library](https://github.com/synman/bambu-printer-manager) developed specifically for interacting with `Bambu Lab` printers.

The camera is served by the [bambu-mse-stream](https://github.com/synman/bambu-mse-stream) relay, a separate process in the same container. It serves A1/P1/P1S (TCP+TLS stills) and H2D/X1/P2S (RTSPS H.264) printers as one fragmented-MP4 stream on the internal port `8091`, which NGINX proxies at `/webcam/`. It replaces the earlier `webcamd`, `go2rtc` and in-process MJPEG setups; do not configure any of them for a current image.

## Become a Sponsor
While caffiene and sleepness nights drive the delivery of this project, they unfortunately do not cover the financial expense necessary to further its development.  Please consider becoming a `bambu-printer-manager` sponsor today!

[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-red?style=for-the-badge&logo=github)](https://github.com/sponsors/synman)

## Installation
```
# Configure the host, access code, and serial # environment variables and
# map the NGINX listener to a host port to launch the container

docker run \
       -e BAMBU_HOSTNAME='PRINTER_HOSTNAME_OR_IP' \
       -e BAMBU_ACCESS_CODE='PRINTER_ACCESS_CODE' \
       -e BAMBU_SERIAL_NUMBER='PRINTER_SERIAL_NUMBER' \
       -p 80:8080 \
       --name bambu-printer-manager synman/bambu-printer-manager
```
`BAMBU_SERIAL_NUMBER` must contain only letters and digits — the container validates this at startup (it exits immediately if not) since the value is also used as a directory name for staged uploads/downloads (see [Volumes](#volumes) below).

## Usage
To use `bambu-printer-manager` you only need to pull the image, configure a couple environment variables, and map the `NGINX` listener (port 8080) to a usable port on the host machine.  You then access it like you would any other web based application.

![Cards](https://github.com/synman/bambu-printer-manager/assets/1299716/5015c3ff-dbde-4427-8e6c-ba0ec9a18588)
![Charts](https://github.com/synman/bambu-printer-manager/assets/1299716/9e1aae05-9fca-4e42-a8d4-8d53c5db53de)
![Control](https://github.com/synman/bambu-printer-manager/assets/1299716/ac99d2b5-0df0-465e-a505-5d7be5828514)
![Filament](https://github.com/synman/bambu-printer-manager/assets/1299716/f410b8f0-16c0-4db2-84d2-d85314cf688d)
![Files](https://github.com/synman/bambu-printer-manager/assets/1299716/22f0d7c9-5812-4475-8cbe-5eea73b63bef)

<p float="center">
  <img src="https://github.com/synman/bambu-printer-manager/assets/1299716/a1c170e5-f332-4ec9-b35d-6b773c67eac8" width="300px" />
  <img src="https://github.com/synman/bambu-printer-manager/assets/1299716/1bdfec3a-4379-4c8f-b93b-3bfdb06de3a6" width="300px" />
  <img src="https://github.com/synman/bambu-printer-manager/assets/1299716/b7f5af63-2340-4e56-9d65-4821b5911782" width="300px" />
</p>

The app turns the chamber light on when a job starts and off when it finishes. On a printer with a door sensor, opening the door turns it on, and closing it turns it off unless a job is under way. If the printer is off, the app still starts and reconnects by itself when the printer answers.

## Volumes

Run one container per printer. Three folders are worth mounting, and several containers may share the host folders:

| Container path | Mode | Holds | Sharing between containers |
|---|---|---|---|
| `/bambu-printer-app/api/uploads` | rw | files uploaded from your computer, and files downloaded from the printer, staged before they are sent on | Safe. BPA stages under `uploads/<BAMBU_SERIAL_NUMBER>/`, so two printers' files with the same name can no longer overwrite each other or be sent to the wrong printer. |
| `/nginx` | ro | custom NGINX confs and `.htpasswd` (see [Custom NGINX Configuration](#custom-nginx-configuration)) | Safe. Each container picks its own conf with `BAMBU_CUSTOM_NGINX_CONF`. |
| `/root/.bpm` | rw | `bambu-printer-manager`'s cache: the current job's record, elapsed-print-time records and 3mf metadata, all filed under the printer's serial | Safe to share, since everything is filed by serial. Without a mount, the cache is lost on every image update. |

```bash
docker run -d \
    ... \
    -v /path/to/uploads:/bambu-printer-app/api/uploads \
    -v /path/to/nginx-configs:/nginx:ro \
    -v /path/to/bpm-cache:/root/.bpm \
    -p 80:8080 \
    --name bambu-printer-manager synman/bambu-printer-manager
```

## Custom NGINX Configuration

The container provides a flexible NGINX configuration system that allows you to override the default reverse proxy settings. This is particularly useful for implementing security features like HTTP Basic Authentication.

### Using BAMBU_CUSTOM_NGINX_CONF

Set the `BAMBU_CUSTOM_NGINX_CONF` environment variable to specify a custom NGINX configuration file:

```dockerfile
ENV BAMBU_CUSTOM_NGINX_CONF="/nginx/custom-nginx.conf"
```

Mount your custom configuration directory when starting the container:

```bash
docker run -d \
    -e BAMBU_HOSTNAME="192.168.1.100" \
    -e BAMBU_ACCESS_CODE="12345678" \
    -e BAMBU_SERIAL_NUMBER="01S00A123456789" \
    -e BAMBU_CUSTOM_NGINX_CONF="/nginx/nginx-auth.conf" \
    -v /path/to/your/nginx-configs:/nginx:ro \
    -p 80:8080 \
    --name bambu-printer-manager synman/bambu-printer-manager
```

### Authentication Example

The camera is served the same way for every printer model, by the camera relay on `127.0.0.1:8091`, so a single config with HTTP Basic Authentication covers frontend, API, Socket.IO and video for any printer. The image ships one, `docker/nginx/nginx-auth.conf`:

#### nginx-auth.conf (all printer models)

```nginx
# BPA reverse proxy with basic auth, for a container reachable beyond a trusted LAN.
#
# The same as nginx.conf plus `auth_basic` on the server, so every location (/, /api/,
# /socket.io/, /webcam/) asks for a password; only /manifest.json stays open so a phone can
# install the app before it signs in. One conf serves every printer model and every
# container: mount a folder holding this file and an .htpasswd at /nginx and point
# BAMBU_CUSTOM_NGINX_CONF at /nginx/nginx-auth.conf (see docs/operators-guide.md).
#
# Keep this file and nginx.conf in step: a location added to one belongs in the other.

worker_processes 2;

# No log file in the container: errors go to the container's own output, which Docker
# bounds, and the access log is off. nginx's built-in files have no bound.
error_log stderr warn;

events {
    worker_connections 256;
}

http {
    access_log off;

    server {
        listen 8080;
        port_in_redirect off;

        include /etc/nginx/mime.types;

        auth_basic "Private System";
        auth_basic_user_file /nginx/.htpasswd;

        # --- The web app manifest, open so the app can be installed before signing in ---
        location = /manifest.json {
            auth_basic off;
            root /bambu-printer-app/dist;
            add_header Cache-Control "no-cache";
        }

        # --- Location block for the Vite frontend ---
        location / {
            root /bambu-printer-app/dist;
            index index.html;
            try_files $uri $uri/ /index.html;
            add_header Cache-Control "no-cache";
            add_header X-Powered-By "vite";
            add_header X-Forward-To-Url "file:///bambu-printer-app/dist$uri";
        }

        # --- Location block for the API service ---
        location /api/ {
            proxy_intercept_errors on;
            error_page 503 @custom_503_python;

            client_max_body_size 150M;

            # JSON is gzipped: a day of chart history is ~1.6 MB raw and ~9x smaller
            # gzipped. Only /api/, never /webcam/, whose stream must not be buffered.
            gzip on;
            gzip_types application/json;
            gzip_min_length 1024;
            gzip_proxied any;
            gzip_vary on;
            proxy_pass http://127.0.0.1:5000;

            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            add_header Cache-Control "no-cache";
            add_header X-Powered-By "api";
            add_header X-Forward-To-Url "http://$proxy_host$uri$is_args$args";
        }

        # --- Location block for Socket.IO (WebSocket upgrade) ---
        location /socket.io/ {
            proxy_pass http://127.0.0.1:5000;

            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

            proxy_read_timeout 86400;
        }

        # --- Location block for the camera relay (bambu-mse-stream on :8091) ---
        location /webcam/ {
            proxy_intercept_errors on;
            error_page 502 503 @custom_503_webcam;

            proxy_pass http://127.0.0.1:8091/;
            proxy_http_version 1.1;

            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

            add_header Cache-Control "no-cache";
            add_header X-Powered-By "camera";
            add_header X-Forward-To-Url "http://$proxy_host$uri$is_args$args";

            # The live fMP4 is an unbounded chunked response: never buffer or cache it.
            proxy_buffering off;
            proxy_cache off;

            # 24h idle timeout for long-lived stream connections.
            proxy_read_timeout 86400;
        }

        # --- Named location for the API 503 error page ---
        location @custom_503_python {
            root /etc/nginx/errors;
            internal;
            try_files /503-no-python.http =503;
        }

        # --- Named location for the Webcam 503 error page ---
        location @custom_503_webcam {
            root /etc/nginx/errors;
            internal;
            try_files /503-no-webcam.http =503;
        }
    }
}
```

This is the default config (`docker/nginx/nginx.conf`) plus Basic Auth, with `/manifest.json` left open. All printer models proxy `/webcam/` to the same upstream, `http://127.0.0.1:8091/`, the camera relay, so there is only one config to maintain.

### Managing Password Files

To use Basic Authentication, create a `.htpasswd` file with bcrypt-hashed passwords:

**Using htpasswd (most Linux distributions, macOS Homebrew):**
```bash
# Create new password file with first user
htpasswd -Bc /path/to/your/nginx-configs/.htpasswd username

# Add additional users
htpasswd -B /path/to/your/nginx-configs/.htpasswd another_user
```

**Using openssl (alternative method):**
```bash
# Generate password hash
echo "username:$(openssl passwd -apr1 your_password)" > /path/to/your/nginx-configs/.htpasswd

# Add additional users
echo "another_user:$(openssl passwd -apr1 another_password)" >> /path/to/your/nginx-configs/.htpasswd
```

**Using Python (cross-platform):**
```python
import bcrypt

username = "admin"
password = "your_password"
hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

with open('.htpasswd', 'w') as f:
    f.write(f"{username}:{hashed}\n")
```

The mounted directory should contain both your custom NGINX config and the `.htpasswd` file:
```
/path/to/your/nginx-configs/
├── nginx-auth.conf
└── .htpasswd
```

**Security Notes:**
- Mount the directory as read-only (`:ro`) to prevent container modifications
- Use bcrypt (`-B` flag) for password hashing - it's more secure than MD5/SHA
- Never commit `.htpasswd` files to version control
- Consider using strong, randomly generated passwords for production deployments

## Video Stream
No configuration is needed. The camera relay detects the camera family from the printer's ports and picks the protocol, TCP+TLS for A1/P1/P1S, RTSPS for H2D/X1/P2S. It serves `/webcam/stream.mp4` (live fragmented MP4), `/webcam/snapshot.jpg`, `/webcam/stats` and its own viewer page at `/webcam/`. The `BAMBU_VIDEO_STREAM_TYPE` variable from earlier versions is no longer read.

## External Chamber Heating
This is an `advanced` feature of the container that allows you to use a [heater](https://www.amazon.com/Safety-Energy-saving-Portable-Desktop-Electric/dp/B07573FKSG?th=1) to control the atmosphere within your printer's enclosure. This is very helpful if you have an A1 in an enclosure and want to print exotic filaments such as ABS, ASA, Polycarbonite, and Nylon.

Home Assistant runs the thermostat: a Generic Thermostat over the heater plug or plugs, using the chamber temperature sensor. The container is a relay. It shows the chamber temperature and target, and it passes a target request on. The two MQTT topics sit under a prefix, and temperatures are in °C:

- `<prefix>/state` is retained and published by Home Assistant as JSON `{"temp_c": <float>, "target_c": <int>}`. `target_c` is `0` while the heater is off.
- `<prefix>/target/set` is published by the container when a target is set, and with `0` when a job finishes. `0` means off.

Home Assistant needs two automations: one that turns `<prefix>/target/set` into the thermostat's mode and target, and one that publishes `<prefix>/state` when the thermostat changes. A full reference config is in the bambu-printer-app operators guide, `docs/operators-guide.md`, section "External chamber heater".

Configure the `bambu-printer-manager` container with:
```dockerfile
ENV INTEGRATED_EXTERNAL_HEATER="TRUE"

ENV CHAMBER_MODE="relay"
ENV CHAMBER_TOPIC_PREFIX="<prefix>"
ENV CHAMBER_MQTT_HOST="MQTT_SERVER_HOST_OR_IP"
ENV CHAMBER_MQTT_PORT="1883"
ENV CHAMBER_MQTT_USER="MQTT_USER_NAME"
ENV CHAMBER_MQTT_PASS="MQTT_PASSWORD"
```
Once everything is configured properly, you will be able to monitor your chamber's temperature and set a target temperature for it the same
way you monitor temperature and set target values for the tool (extruder), the bed, and, the part cooling fan.

### Legacy thermostat mode (deprecated)
The container's own on/off thermostat still works for backwards compatibility when `CHAMBER_MODE` is `legacy` or unset. It is deprecated.
```dockerfile
ENV INTEGRATED_EXTERNAL_HEATER="TRUE"

ENV CHAMBER_MQTT_HOST="MQTT_SERVER_HOST_OR_IP"
ENV CHAMBER_MQTT_PORT="1883"
ENV CHAMBER_MQTT_USER="MQTT_USER_NAME"
ENV CHAMBER_MQTT_PASS="MQTT_PASSWORD"
ENV CHAMBER_TARGET_TOPIC="bambu-printer-manager/chamber_target"
ENV CHAMBER_TEMPERATURE_TOPIC="CHAMBER_TEMPERATURE_TOPIC"
ENV CHAMBER_REQUESTED_STATE_TOPIC="HEATER_REQUESTED_STATE_TOPIC"
ENV CHAMBER_CURRENT_STATE_TOPIC="HEATER_CURRENT_STATE_TOPIC"
ENV CHAMBER_STATE_ON_VALUE="on"
ENV CHAMBER_STATE_OFF_VALUE="off"
```
In legacy mode the temperature topic is read in °F.

<p float="center">
  <img src="https://github.com/synman/bambu-printer-manager/assets/1299716/56f011c4-2fa5-44de-8f2d-6f1a3abb89a9" />
</p>

## External Exhaust Fan
Use this for an enclosure exhaust fan that Home Assistant switches on or off. It suits a printer with no exhaust fan of its own, such as an A1. The container shows it as an exhaust fan at 0% or 100%, and passes an on or off request on. It works with or without External Chamber Heating.

The fan uses two MQTT topics under its own prefix:
- `<prefix>/state` is retained and published by Home Assistant as JSON, `{"exhaust_pct": 0}` or `{"exhaust_pct": 100}`.
- `<prefix>/set` is published by the container as `100` or `0` when the fan is set.

Home Assistant needs two automations, one per topic. A full reference config is in the bambu-printer-app operators guide, `docs/operators-guide.md`, section "External exhaust fan".
```dockerfile
ENV INTEGRATED_EXTERNAL_EXHAUST_FAN="TRUE"
ENV EXHAUST_FAN_TOPIC_PREFIX="<prefix>"
ENV CHAMBER_MQTT_HOST="MQTT_SERVER_HOST_OR_IP"
ENV CHAMBER_MQTT_PORT="1883"
ENV CHAMBER_MQTT_USER="MQTT_USER_NAME"
ENV CHAMBER_MQTT_PASS="MQTT_PASSWORD"
```
The four broker variables are the same ones External Chamber Heating uses. Set them once when both are enabled.

For library users: with `BambuConfig(external_exhaust_fan=True)`, the state parser leaves `climate.exhaust_fan_speed_percent` and `climate.zone_exhaust_percent` as they were. `BambuPrinter.set_exhaust_fan_speed(value)` sets both, and `set_exhaust_fan_speed_target_percent` only stores the value and publishes nothing.

## Logging
The app writes `api/output.log`, rotated at `BPA_LOG_MAX_BYTES` (10 MB), keeping `BPA_LOG_KEEP` (5) gzipped old files for up to `BPA_LOG_MAX_DAYS` (14) days. `BPA_LOG_LEVEL` (`DEBUG`, `INFO` or `WARNING`, default `INFO`) sets the level, and `BPA_LOG_SWITCH` names a switch file that changes it while the app runs.

## Troubleshooting
If you are geting a `port is already in use` type error, it is likely because you are trying to run the container using the host's
network.  It is recommended that you run the `bambu-printer-manager` container on a bridged network.  Behind the "public" port exposed by
NGINX (`8080`), it also requires exclusive access to ports `5000` (the Flask/gunicorn backend) and `8091` (the camera relay).
Some hosts, such as Synology DSM, use port `5000` themselves and this will cause problems.

Verify your printer's information.  You must know its routable IP Address, access code, and serial #. You can find each of these on
your printer's display.  These must match your Docker container's applicable environment variable values.
```docker
ENV BAMBU_HOSTNAME="PRINTER_HOST_OR_IP"
ENV BAMBU_ACCESS_CODE="PRINTER_ACCESS_CODE"
ENV BAMBU_SERIAL_NUMBER="PRINTER_SERIAL_NUMBER"
```
So long as the backend api (api/api.py) is running, there a number of useful http endpoints you can call to assist with troubleshooting.

* `http://{container_host_ip}:{container_host_port}/api/ping` - Liveness probe (`{"status": "alive"}` whenever the backend process is up, regardless of printer connection). This is what the container's own `HEALTHCHECK` polls.

* `http://{container_host_ip}:{container_host_port}/api/health_check` - This service route dumps the entire [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) attribute
structure as a `json` document and adds a general success / failure node at the bottom. Unlike `/api/ping`, this one reports failure when the printer has sent no recent data and no spools are known.

* `http://{container_host_ip}:{container_host_port}/api/toggle_verbosity` - This service route raises the app's log level to `DEBUG` for 30 minutes; a second call without `verbose=true` puts it back. `?verbose=true` also logs the printer library's debug lines and every printer message.

* `http://{container_host_ip}:{container_host_port}/api/trigger_printer_refresh` - This service route requests the printer send full status and version
reports (when already connected), or starts a background reconnect otherwise.

* `http://{container_host_ip}:{container_host_port}/api/dump_log` - This service route serves the current application log file (rotated old files are not included).

* `http://{container_host_ip}:{container_host_port}/api/truncate_log` - This service route truncates the current application log to zero bytes (it does not delete the file).

* `http://{container_host_ip}:{container_host_port}/api/toggle_session` - This service route pauses or resumes the [`BambuPrinter`](reference/bpm/bambuprinter.md#bpm.bambuprinter.BambuPrinter) session.  This may be
helpful on machines such as the `A1` where only one client can be connected at a time.

## API Documentation

For complete REST API documentation including all endpoints, parameters, response formats, and usage examples, see the [API Reference](api-reference.md).

The API provides full programmatic control over:

- Printer status and telemetry
- Temperature and fan control
- Print job management
- Filament and AMS operations
- File management (SD card)
- Advanced settings and diagnostics

If you encounter an issue you need help with, feel free to open a ticket at [GitHub](https://github.com/synman/bambu-printer-manager/issues).

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.3 | 2026-12-25 | Checked against the code of 2026-12-25: the camera is the bambu-mse-stream relay; the Basic Auth example is the image's own `nginx-auth.conf`; added logging, chamber light and reconnect behaviour; corrected the service routes |
| 1.2 | 2026-09-27 | Verification pass against current source: replaced the retired `webcamd`/`go2rtc`/`BAMBU_VIDEO_STREAM_TYPE` architecture with the embedded per-model camera server (port 8091); corrected the backend server (gunicorn/gthread, not Waitress); consolidated the two MJPEG/RTSPS custom-auth NGINX examples into one, added the `/socket.io/` location and corrected the webcam `proxy_pass` target; fixed `toggle_verbosity` and `truncate_log` behaviour and the Troubleshooting port list; added `/api/ping` and the `BAMBU_SERIAL_NUMBER` validation note |
| 1.1 | 2026-02-25 | Documentation updates for REST API reference and authentication configuration |
| 1.0 | 2026-02-23 | Initial container deployment documentation |
