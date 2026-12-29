# Runner connection prototype (throwaway)

Resolves [issue #8](https://github.com/Pottassiuw/Bluds/issues/8): outbound authenticated transport through Caddy under ADR 0002 (Blood server on loopback plaintext, Caddy terminating TLS, runner using `curl` subprocess with credentials never in argv).

## Verdict

Use **SSE (`curl -N`) + HTTP POST (`curl`)** over HTTPS behind Caddy (`flush_interval -1`, compression disabled on the events path), with `curl --config -` (stdin) for credentials.

Rejected: **`curl -T . -N wss://...` CLI WebSocket**. Tested on `curl 8.24.0` through Caddy: it concatenates frame payloads with no delimiter, dumps raw Close frame bytes (`\x03\xe8revoked`) into stdout, and hangs waiting on stdin after server-initiated Close + TCP FIN.

## Run

Requires Blood `0.0.26`, `curl`, `openssl`, `python3`, and Docker with `caddy:2-alpine`:

```sh
cd spikes/runner-conn && blood pkg lock && blood build -o ../../build/runner_conn_spike
cd ../.. && python3 spikes/runner-conn/test_runner_conn.py
```

Tested on x86-64 PC only (Raspberry Pi 4 / Debian 13 `curl 8.14.1` not yet tested).
