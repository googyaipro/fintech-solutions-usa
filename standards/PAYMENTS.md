# Standard: Payment Processing & Financial Integrity

## 1. Core Financial Invariants
1. **No Floating-Point Money**:
   - NEVER use `float` for monetary amounts, taxes, or discounts.
   - Represent all amounts strictly as integer **minor units** (`amount_minor: int`, e.g., cents, kopecks, or Telegram Stars `XTR`) alongside a 3-letter ISO 4217 currency code (`USD`, `EUR`, `RUB`, `XTR`).
2. **Two-Phase Intent & Idempotency**:
   - Every checkout follows a persistent state machine: `CREATED` -> `IN_FLIGHT` -> `COMMITTED` / `FAILED` / `REFUNDED`.
   - Pass an immutable `idempotency_key` on outgoing checkout creation calls to prevent double charges on network retries.
   - Persist and deduplicate incoming webhooks via `UNIQUE (provider, provider_event_id)` before granting entitlements.
3. **Never Trust Client Redirects**:
   - Never unlock paid features on `success_url` browser redirects or client callbacks.
   - Provision access **exclusively** after server-to-server cryptographic webhook verification (`COMMITTED`) or confirmed Telegram `SuccessfulPayment`.
4. **Cryptographic Webhook Verification**:
   - Compute HMAC signatures strictly against the **raw, unparsed HTTP request body bytes** using constant-time comparison (`hmac.compare_digest`).
   - Enforce timestamp tolerance (`<= 300s` replay window) when the gateway provides signed timestamps.
   - Return `HTTP 200 OK` immediately after persisting the verified event / enqueuing fulfillment to avoid provider retry storms.

---

## 2. PCI DSS & Privacy Alignment
- **SAQ A Minimal Scope**: Never collect, process, or store raw card numbers (PAN), CVVs, or magnetic stripe data on application servers. Use provider-hosted checkouts, payment links, or official tokenized JS/Mobile SDKs.
- **PII Protection**: Route all payment logs and alerts through `PIIRedactingFilter` / `mask_pii()` (`standards/PRIVACY.md`). Store only minimal correlation IDs (`user_id`, `provider_payment_id`).
- **Mandatory RLS**: Database payment ledgers MUST enable PostgreSQL Row Level Security (`ENABLE ROW LEVEL SECURITY`) with `auth.uid() = user_id` read isolation (`standards/SUPABASE.md`), reserving mutations strictly for verified backend workers (`service_role`).

---

## 3. Multi-Provider Adapter Architecture
Business logic MUST interact with a uniform `PaymentProvider` Protocol (`templates/payments/`), decoupling domain entitlements from gateway SDKs:

| Market / Channel | Recommended Gateways | Key Compliance & Technical Notes |
| :--- | :--- | :--- |
| **Telegram Bots (Digital Goods)** | **Telegram Stars (`XTR`)** / Native Bot Payments | Must answer `pre_checkout_query` within **10 seconds** (`< 2s` target). Persist `telegram_payment_charge_id` for `refundStarPayment`. Required by Apple/Google policies for in-bot digital goods. |
| **EU / UK / US SaaS** | **Paddle** / **Lemon Squeezy** (Merchant of Record) or **Stripe** | MoR providers handle global VAT/Sales Tax & invoicing automatically. Stripe requires explicit `Stripe-Signature` raw-body verification and tax setup. |
| **RF Market (54-ФЗ / НПД)** | **YooKassa**, **CloudPayments**, **Prodamus** | Pass structured `ReceiptItem` payloads for 54-ФЗ / self-employed NPD ("Мой налог") fiscalization. Support SBP QR & local cards. |

---

## 4. Reconciliation & Lifecycle Resilience
- **Pre-Flight Reconciliation**: Run a scheduled background check on stale `IN_FLIGHT` intents older than 15 minutes (`get_stale_in_flight(900)`) and query `provider.fetch_payment_status()` to recover from missed webhooks.
- **Refunds & Chargebacks**: Handle `REFUNDED` / `DISPUTED` webhook events deterministically — revoke user entitlements and dispatch an immediate Admin HQ alert.
