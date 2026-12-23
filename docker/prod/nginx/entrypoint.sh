#!/bin/sh

set -eu

: "${DOMAIN:?DOMAIN is required}"

API_PREFIX="${API_PREFIX:-/api/v1}"

NGINX_CLIENT_MAX_BODY_SIZE="${NGINX_CLIENT_MAX_BODY_SIZE:-50m}"

NGINX_PROXY_CONNECT_TIMEOUT="${NGINX_PROXY_CONNECT_TIMEOUT:-5s}"

NGINX_PROXY_READ_TIMEOUT="${NGINX_PROXY_READ_TIMEOUT:-60s}"

NGINX_PROXY_SEND_TIMEOUT="${NGINX_PROXY_SEND_TIMEOUT:-60s}"

export DOMAIN
export API_PREFIX
export NGINX_CLIENT_MAX_BODY_SIZE
export NGINX_PROXY_CONNECT_TIMEOUT
export NGINX_PROXY_READ_TIMEOUT
export NGINX_PROXY_SEND_TIMEOUT


validate_configuration() {
    if [ "${#DOMAIN}" -gt 253 ]; then
        echo "DOMAIN is too long." >&2
        exit 1
    fi

    if ! printf '%s' "$DOMAIN" | grep -Eq \
        '^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$'
    then
        echo "Invalid DOMAIN. Use a lowercase DNS hostname." >&2
        exit 1
    fi

    case "$DOMAIN" in
        example.com|*.example.com)
            echo "Replace the example domain." >&2
            exit 1
            ;;
    esac

    if ! printf '%s' "$API_PREFIX" | grep -Eq \
        '^(/[a-zA-Z0-9_-]+)+$'
    then
        echo "Invalid API_PREFIX." >&2
        exit 1
    fi

    if ! printf '%s' "$NGINX_CLIENT_MAX_BODY_SIZE" | grep -Eq \
        '^[1-9][0-9]*[kKmMgG]?$'
    then
        echo "Invalid NGINX_CLIENT_MAX_BODY_SIZE." >&2
        exit 1
    fi

    for timeout in \
        "$NGINX_PROXY_CONNECT_TIMEOUT" \
        "$NGINX_PROXY_READ_TIMEOUT" \
        "$NGINX_PROXY_SEND_TIMEOUT"
    do
        if ! printf '%s' "$timeout" | grep -Eq \
            '^[1-9][0-9]*(ms|s|m|h)$'
        then
            echo "Invalid Nginx proxy timeout." >&2
            exit 1
        fi
    done
}


TEMPLATE_DIR="/etc/nginx/custom-templates"

CONFIG_FILE="/etc/nginx/conf.d/site.conf"

BACKUP_FILE="/etc/nginx/site.conf.backup"

CERT_DIR="/etc/letsencrypt/live/$DOMAIN"

CERTIFICATE="$CERT_DIR/fullchain.pem"

PRIVATE_KEY="$CERT_DIR/privkey.pem"

SUBSTITUTIONS='${DOMAIN} ${API_PREFIX} ${NGINX_CLIENT_MAX_BODY_SIZE} ${NGINX_PROXY_CONNECT_TIMEOUT} ${NGINX_PROXY_READ_TIMEOUT} ${NGINX_PROXY_SEND_TIMEOUT}'


certificate_exists() {
    [ -s "$CERTIFICATE" ] && \
    [ -s "$PRIVATE_KEY" ]
}


certificate_fingerprint() {
    certificate_exists || return 1

    sha256sum \
        "$CERTIFICATE" \
        "$PRIVATE_KEY" 2>/dev/null
}


render_configuration() {
    template_name="$1"

    output_file="$2"

    envsubst "$SUBSTITUTIONS" \
        < "$TEMPLATE_DIR/$template_name" \
        > "$output_file"
}


activate_configuration() {
    template_name="$1"

    render_configuration \
        "$template_name" \
        "$CONFIG_FILE.new" || return 1

    if [ -f "$CONFIG_FILE" ]; then
        cp "$CONFIG_FILE" "$BACKUP_FILE" || return 1
    fi

    mv "$CONFIG_FILE.new" "$CONFIG_FILE" || return 1

    if ! nginx -t; then
        echo "Nginx configuration validation failed." >&2

        if [ -f "$BACKUP_FILE" ]; then
            mv "$BACKUP_FILE" "$CONFIG_FILE"
        else
            rm -f "$CONFIG_FILE"
        fi

        return 1
    fi

    if ! nginx -s reload; then
        echo "Nginx reload failed." >&2

        if [ -f "$BACKUP_FILE" ]; then
            mv "$BACKUP_FILE" "$CONFIG_FILE"
        fi

        return 1
    fi

    rm -f "$BACKUP_FILE"

    return 0
}


watch_certificates() {
    active_fingerprint="$1"

    while :; do
        sleep 10

        if ! new_fingerprint="$(certificate_fingerprint)"; then
            continue
        fi

        if [ "$new_fingerprint" = "$active_fingerprint" ]; then
            continue
        fi

        echo "New or updated SSL certificate detected."

        if activate_configuration "https.conf.template"; then
            active_fingerprint="$new_fingerprint"

            echo "HTTPS configuration successfully activated."
        else
            echo "Keeping the previous Nginx configuration." >&2
        fi
    done
}


validate_configuration

echo "Initializing Nginx for domain: $DOMAIN"

rm -f "$BACKUP_FILE"

render_configuration \
    "proxy.conf.template" \
    "/etc/nginx/proxy.conf"

initial_fingerprint=""

if certificate_exists; then
    echo "Existing SSL certificate detected."

    render_configuration \
        "https.conf.template" \
        "$CONFIG_FILE"

    if nginx -t; then
        initial_fingerprint="$(certificate_fingerprint || true)"

        echo "Starting in HTTPS mode."
    else
        echo "Existing SSL configuration is invalid." >&2

        render_configuration \
            "http.conf.template" \
            "$CONFIG_FILE"

        echo "Falling back to HTTP initialization mode."
    fi

else
    render_configuration \
        "http.conf.template" \
        "$CONFIG_FILE"

    echo "No SSL certificate found."
    echo "Starting in HTTP initialization mode."
fi

nginx -t

watch_certificates "$initial_fingerprint" &

exec nginx -g "daemon off;"
