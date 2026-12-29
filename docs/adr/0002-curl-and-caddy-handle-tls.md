# curl and Caddy handle TLS

Blood has its own TLS, but it is unaudited and its authors advise against using it in production. The daemon carries user credentials all day, so outgoing requests go through `curl`, and Caddy sits in front of the daemon when it accepts connections from other machines.

## Consequences

- Both are extra programs to install. Do not replace them with Blood's HTTP client to remove a dependency until its TLS has been audited.
- Tokens must never appear in `curl` arguments, where other users of the machine could read them.
