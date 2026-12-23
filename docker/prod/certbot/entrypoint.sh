#!/bin/sh

set -eu

: "${DOMAIN:?DOMAIN is required}"

: "${CERTBOT_EMAIL:?CERTBOT_EMAIL is required}"

CERTBOT_STAGING="${CERTBOT_STAGING:-0}"

CERT_DIR="/etc/letsencrypt/live/$DOMAIN"

CERTIFICATE="$CERT_DIR/fullchain.pem"

PRIVATE_KEY="$CERT_DIR/privkey.pem"

WEBROOT="/var/www/certbot"

child_pid=""

shutdown() {
    if [ -n "$child_pid" ]; then
        kill -TERM "$child_pid" 2>/dev/null || true

        wait "$child_pid" 2>/dev/null || true
    fi

    exit 0
}

trap shutdown TERM INT


run_command() {
    "$@" &

    child_pid=$!

    result=0

    wait "$child_pid" || result=$?

    child_pid=""

    return "$result"
}


validate_configuration() {
    if [ "${#DOMAIN}" -gt 253 ]; then
        echo "DOMAIN is too long." >&2
        exit 1
    fi

    if ! printf '%s' "$DOMAIN" | grep -Eq \
        '^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$'
    then
        echo "Invalid DOMAIN." >&2
        exit 1
    fi

    case "$DOMAIN" in
        example.com|*.example.com)
            echo "Replace the example domain." >&2
            exit 1
            ;;
    esac

    case "$CERTBOT_EMAIL" in
        admin@example.com)
            echo "Replace the example email address." >&2
            exit 1
            ;;
        *@*.*)
            ;;
        *)
            echo "Invalid CERTBOT_EMAIL." >&2
            exit 1
            ;;
    esac

    case "$CERTBOT_STAGING" in
        0|1)
            ;;
        *)
            echo "CERTBOT_STAGING must be 0 or 1." >&2
            exit 1
            ;;
    esac
}


certificate_exists() {
    [ -s "$CERTIFICATE" ] && \
    [ -s "$PRIVATE_KEY" ]
}


issue_certificate() {
    echo "Requesting SSL certificate for $DOMAIN."

    set -- certbot certonly \
        --webroot \
        --webroot-path "$WEBROOT" \
        --non-interactive \
        --agree-tos \
        --email "$CERTBOT_EMAIL" \
        --cert-name "$DOMAIN" \
        --keep-until-expiring \
        -d "$DOMAIN"

    if [ "$CERTBOT_STAGING" = "1" ]; then
        set -- "$@" --staging

        echo "Using Let's Encrypt staging environment."
    fi

    run_command "$@"
}


renew_certificate() {
    echo "Checking certificate renewal for $DOMAIN."

    run_command certbot renew \
        --non-interactive \
        --cert-name "$DOMAIN"
}


validate_configuration

mkdir -p "$WEBROOT/.well-known/acme-challenge"

chmod 755 \
    "$WEBROOT" \
    "$WEBROOT/.well-known" \
    "$WEBROOT/.well-known/acme-challenge"

echo "Certbot automatic certificate management started."

retry_delay=900

while :; do
    if certificate_exists; then
        if renew_certificate; then
            echo "Certificate renewal check completed."

            retry_delay=900

            echo "Next check in 12 hours."

            run_command sleep 43200
        else
            echo "Certificate renewal failed." >&2

            echo "Retry in $retry_delay seconds." >&2

            run_command sleep "$retry_delay"

            retry_delay=$((retry_delay * 2))

            if [ "$retry_delay" -gt 21600 ]; then
                retry_delay=21600
            fi
        fi

    else
        if issue_certificate && certificate_exists; then
            echo "SSL certificate successfully obtained."

            retry_delay=900

            echo "Next check in 12 hours."

            run_command sleep 43200
        else
            echo "SSL certificate issuance failed." >&2

            echo "Check DNS, firewall, port 80 and ACME configuration." >&2

            echo "Retry in $retry_delay seconds." >&2

            run_command sleep "$retry_delay"

            retry_delay=$((retry_delay * 2))

            if [ "$retry_delay" -gt 21600 ]; then
                retry_delay=21600
            fi
        fi
    fi
done
