FROM nginx:1.28-alpine

RUN rm -f /etc/nginx/conf.d/default.conf \
    && mkdir -p /etc/nginx/custom-templates

COPY docker/prod/nginx/nginx.conf /etc/nginx/nginx.conf

COPY docker/prod/nginx/templates/ /etc/nginx/custom-templates/

COPY docker/prod/nginx/entrypoint.sh /usr/local/bin/nginx-entrypoint

RUN chmod 755 /usr/local/bin/nginx-entrypoint

EXPOSE 80 443

ENTRYPOINT ["/usr/local/bin/nginx-entrypoint"]

CMD []
