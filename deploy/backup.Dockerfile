FROM postgres:16-alpine
RUN apk add --no-cache openssl
COPY --chmod=755 lib.sh backup.sh restore.sh restore_test.sh /usr/local/bin/
HEALTHCHECK --interval=5m --timeout=10s --start-period=5m --retries=2 CMD ["backup.sh", "check"]
ENTRYPOINT []
CMD ["backup.sh", "loop"]
