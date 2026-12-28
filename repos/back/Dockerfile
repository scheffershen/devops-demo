# Production image of the demo back. One image for every environment:
# nothing about staging or a lab is baked in, it all comes from environment variables at start
# (DATABASE_URL, APP_ENV, BRAND_NAME, S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY, S3_SECRET_KEY). The same image also runs
# the migrations (php bin/migrate.php) and a check of the documents API (php bin/smoke.php).
# Build:  docker build --build-arg APP_VERSION=sha-12345678 -t back:sha-12345678 .
FROM php:8.3.38-cli-alpine

# MySQL driver for PDO.
RUN docker-php-ext-install pdo_mysql

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

WORKDIR /app
COPY public public
COPY src src
COPY bin bin
COPY migrations migrations

# Files up to 5 MB are accepted (the API refuses what is bigger); the server limits sit a little above.
# Several workers: a download or an upload does not block the health check.
ENV PHP_CLI_SERVER_WORKERS=4

EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health || exit 1
CMD ["php", "-d", "upload_max_filesize=6M", "-d", "post_max_size=7M", "-d", "display_errors=0", "-d", "log_errors=1", "-S", "0.0.0.0:80", "public/index.php"]
