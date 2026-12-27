# PK-API

REST API that checks whether ports of the calling machine can be reached from the internet. It only tests the IP address that sends the request. Used by [Port Knocker](../README.md).

## v2

`POST /v2/knock` tests up to 128 ports, TCP and UDP together.

```json
{ "tcp": [22, 80], "udp": [27015] }
```

```json
{
  "ip": "203.0.113.42",
  "results": [
    { "protocol": "tcp", "port": 22, "status": "refused" },
    { "protocol": "tcp", "port": 80, "status": "open" },
    { "protocol": "udp", "port": 27015, "status": "no_response" }
  ]
}
```

| `status` | Meaning |
|---|---|
| `open` | The port answered. A UDP port must answer `PONG` to `PING`. |
| `refused` | The TCP connection was refused. |
| `no_response` | Nothing answered within 2 seconds. |

Errors have the form `{ "error": { "code": "...", "message": "..." } }`:

| HTTP | `code` |
|---|---|
| 400 | `INVALID_BODY`, `INVALID_PORT`, `TOO_MANY_PORTS` |
| 404 | `NOT_FOUND` |
| 429 | `RATE_LIMITED` (20 requests per minute, v1 and v2 together) |
| 500 | `INTERNAL_ERROR` |

## v1

`GET /knock/tcp/:port` and `GET /knock/udp/:port` return `200` when the port is open and `444` otherwise. Kept for the versions of the app already installed.

## Health

`GET /health` returns `{ "status": "ok", "version": "2.0.0" }`, with the version of `package.json`. It is not rate limited.

## Development

```bash
npm ci
npm run dev
npm test
```

## Deployment

The API has no public port. A Caddy container on the same Docker network, `caddy`, handles HTTPS and forwards requests to it:

```
pk.artiqk.fr, pk.ffw36.com, api.ffw36.com {
    reverse_proxy portknocker-api:3000
}
```

`pk.artiqk.fr` is the main address. App v1.2 calls `api.ffw36.com`, and `pk.ffw36.com` is the address in the v2.0 code. Keep a name for as long as installed versions call it.

```bash
docker network create caddy   # once
docker compose up -d --build
```
