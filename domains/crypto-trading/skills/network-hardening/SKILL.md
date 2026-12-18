---
name: network-hardening
description: Secure outbound Nobitex connectivity with TLS verification, endpoint allowlisting, proxy policy and safe failure behavior.
version: 1.0.0
status: draft
---
# Network Hardening

## Purpose
Reduce risks from network interception, endpoint spoofing, unsafe proxies and unstable exchange connectivity.

## Workflow
1. Use official Nobitex hostnames and HTTPS with certificate validation enabled.
2. Do not disable TLS verification or pin undocumented certificates.
3. Define outbound endpoint allowlists and block arbitrary destinations from exchange components.
4. Do not use VPN/proxy routing to bypass Nobitex geographic or security controls.
5. Apply bounded connect/read timeouts and safe retry policy by request type.
6. Protect local IPC and bind management interfaces to loopback unless explicitly secured.
7. Surface DNS, TLS, timeout and policy failures distinctly without exposing credentials.

## Validation
Tests reject invalid certificates, unapproved hosts and insecure transport. Timeouts fail closed. No credential is sent to a non-official endpoint. This skill grants no order authority and cannot enable live trading.
