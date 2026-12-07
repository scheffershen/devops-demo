<?php

declare(strict_types=1);

/** The storage refused or did not answer. The message never contains the endpoint or a key. */
final class StorageException extends RuntimeException
{
}

/** The object does not exist. */
final class ObjectNotFound extends RuntimeException
{
}

/**
 * A minimal S3 client, written by hand so the demo needs no SDK: it signs each request with AWS Signature V4
 * and sends it with curl. It speaks to any S3-compatible server (MinIO here, a cloud provider in a real project),
 * with path-style addresses: <endpoint>/<bucket>/<key>.
 *
 * Settings come from environment variables, like the rest of the back:
 *   S3_ENDPOINT   e.g. http://s3:9000        S3_BUCKET   the bucket of THIS environment
 *   S3_ACCESS_KEY / S3_SECRET_KEY            the key of a user who may use that bucket only
 *   S3_REGION     optional, default us-east-1
 */
final class S3Client
{
    public function __construct(
        private readonly string $endpoint,
        private readonly string $bucket,
        private readonly string $accessKey,
        private readonly string $secretKey,
        private readonly string $region = 'us-east-1',
    ) {
    }

    /** The client described by the environment, or null when storage is not configured. */
    public static function fromEnv(array $env): ?self
    {
        foreach (['S3_ENDPOINT', 'S3_BUCKET', 'S3_ACCESS_KEY', 'S3_SECRET_KEY'] as $name) {
            if (($env[$name] ?? '') === '') {
                return null;
            }
        }

        return new self($env['S3_ENDPOINT'], $env['S3_BUCKET'], $env['S3_ACCESS_KEY'], $env['S3_SECRET_KEY'], $env['S3_REGION'] ?? 'us-east-1');
    }

    /** Stores $body under $key (replaces what was there). */
    public function put(string $key, string $body, string $contentType): void
    {
        [$status] = $this->request('PUT', $key, $body, ['Content-Type: ' . $contentType]);
        if ($status !== 200) {
            throw new StorageException("put refused ($status)");
        }
    }

    /** @return array{0: string, 1: string} body and content type */
    public function get(string $key): array
    {
        [$status, $body, $type] = $this->request('GET', $key);
        if ($status === 404) {
            throw new ObjectNotFound();
        }
        if ($status !== 200) {
            throw new StorageException("get refused ($status)");
        }

        return [$body, $type];
    }

    /** Removes $key. Removing an object that is not there is not an error (S3 answers 204 too). */
    public function delete(string $key): void
    {
        [$status] = $this->request('DELETE', $key);
        if ($status !== 204 && $status !== 200) {
            throw new StorageException("delete refused ($status)");
        }
    }

    /** Throws unless the bucket exists and this key may reach it. */
    public function ping(): void
    {
        [$status] = $this->request('HEAD', '');
        if ($status !== 200) {
            throw new StorageException("bucket not reachable ($status)");
        }
    }

    /** The key derived from the secret for one day, one region and one service (step 2 of Signature V4). */
    public static function signingKey(string $secret, string $date, string $region, string $service): string
    {
        $key = hash_hmac('sha256', $date, 'AWS4' . $secret, true);
        $key = hash_hmac('sha256', $region, $key, true);
        $key = hash_hmac('sha256', $service, $key, true);

        return hash_hmac('sha256', 'aws4_request', $key, true);
    }

    /**
     * The Authorization header of a request. $now is "YYYYMMDDTHHMMSSZ".
     * Signed headers: host, x-amz-content-sha256, x-amz-date.
     */
    public function authorization(string $method, string $path, string $host, string $payloadHash, string $now): string
    {
        $date = substr($now, 0, 8);
        $signed = 'host;x-amz-content-sha256;x-amz-date';
        $canonicalHeaders = "host:$host\nx-amz-content-sha256:$payloadHash\nx-amz-date:$now\n";
        $canonicalRequest = "$method\n$path\n\n$canonicalHeaders\n$signed\n$payloadHash";
        $scope = "$date/{$this->region}/s3/aws4_request";
        $stringToSign = "AWS4-HMAC-SHA256\n$now\n$scope\n" . hash('sha256', $canonicalRequest);
        $signature = hash_hmac('sha256', $stringToSign, self::signingKey($this->secretKey, $date, $this->region, 's3'));

        return "AWS4-HMAC-SHA256 Credential={$this->accessKey}/$scope, SignedHeaders=$signed, Signature=$signature";
    }

    /** @return array{0: int, 1: string, 2: string} status, body, content type */
    private function request(string $method, string $key, string $body = '', array $headers = []): array
    {
        $parts = parse_url($this->endpoint);
        if ($parts === false || empty($parts['host'])) {
            throw new StorageException('bad endpoint');
        }
        $host = $parts['host'] . (isset($parts['port']) ? ':' . $parts['port'] : '');
        $path = '/' . rawurlencode($this->bucket);
        if ($key !== '') {
            $path .= '/' . implode('/', array_map('rawurlencode', explode('/', $key)));
        }
        $now = gmdate('Ymd\THis\Z');
        $payloadHash = hash('sha256', $body);

        $headers[] = 'x-amz-date: ' . $now;
        $headers[] = 'x-amz-content-sha256: ' . $payloadHash;
        $headers[] = 'Authorization: ' . $this->authorization($method, $path, $host, $payloadHash, $now);
        $headers[] = 'Expect:'; // no "100 Continue" round trip

        $curl = curl_init(($parts['scheme'] ?? 'http') . '://' . $host . $path);
        curl_setopt_array($curl, [
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_HTTPHEADER => $headers,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_CONNECTTIMEOUT => 2,
            CURLOPT_TIMEOUT => 20,
        ]);
        if ($method === 'HEAD') {
            curl_setopt($curl, CURLOPT_NOBODY, true);
        }
        if ($body !== '') {
            curl_setopt($curl, CURLOPT_POSTFIELDS, $body);
        }
        $response = curl_exec($curl);
        if ($response === false) {
            curl_close($curl);
            throw new StorageException('storage does not answer');
        }
        $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
        $type = (string) curl_getinfo($curl, CURLINFO_CONTENT_TYPE);
        curl_close($curl);

        return [$status, (string) $response, $type];
    }
}
