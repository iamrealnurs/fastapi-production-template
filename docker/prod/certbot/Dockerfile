FROM certbot/certbot:v5.10.0

COPY docker/prod/certbot/entrypoint.sh /usr/local/bin/certbot-entrypoint

RUN chmod 755 /usr/local/bin/certbot-entrypoint

ENTRYPOINT ["/usr/local/bin/certbot-entrypoint"]

CMD []
