/*
 * Narrow C11 shim bridging Cyzer Gen's Blood code to libsodium.
 *
 * Exports only the six cyzer_* entry points named in app/package.blood. All
 * helpers are static; no global mutable state (libsodium's own init guard is
 * thread-safe). Prototypes are declared locally so the build does not need
 * libsodium development headers, only the shared library.
 *
 * Primitives:
 *   - randombytes_buf                    (OS CSPRNG)
 *   - crypto_pwhash_ALG_ARGON2ID13       (Argon2id password hashing)
 *   - crypto_aead_xchacha20poly1305_ietf (AEAD, 24-byte nonce, 16-byte tag)
 */

#include <stddef.h>
#include <stdint.h>

/* libsodium ABI constants (stable since 1.0.12). */
#define CY_SALT_BYTES 16u
#define CY_KEY_BYTES 32u
#define CY_NONCE_BYTES 24u
#define CY_TAG_BYTES 16u
#define CY_ALG_ARGON2ID13 2

#define CY_OK 0
#define CY_ERR_INIT (-1)
#define CY_ERR_AUTH (-2)
#define CY_ERR_PARAM (-3)

_Static_assert(sizeof(unsigned long long) == sizeof(uint64_t), "uint64_t must match unsigned long long");
_Static_assert(sizeof(size_t) >= 4u, "size_t must be at least 32 bits");

extern int sodium_init(void);
extern void randombytes_buf(void *buf, size_t size);
extern int crypto_pwhash(unsigned char *out, unsigned long long outlen,
                         const char *passwd, unsigned long long passwdlen,
                         const unsigned char *salt,
                         unsigned long long opslimit, size_t memlimit,
                         int alg);
extern int crypto_aead_xchacha20poly1305_ietf_encrypt(
    unsigned char *c, unsigned long long *clen_p,
    const unsigned char *m, unsigned long long mlen,
    const unsigned char *ad, unsigned long long adlen,
    const unsigned char *nsec,
    const unsigned char *npub, const unsigned char *k);
extern int crypto_aead_xchacha20poly1305_ietf_decrypt(
    unsigned char *m, unsigned long long *mlen_p,
    unsigned char *nsec,
    const unsigned char *c, unsigned long long clen,
    const unsigned char *ad, unsigned long long adlen,
    const unsigned char *npub, const unsigned char *k);
extern void sodium_memzero(void *pnt, size_t len);

static int cy_init(void) {
    return sodium_init() < 0 ? CY_ERR_INIT : CY_OK;
}

static int cy_valid_buf(const uint8_t *p, size_t n) {
    return n == 0u || p != NULL;
}

int32_t cyzer_random_bytes(uint8_t *out, size_t len) {
    if (!cy_valid_buf(out, len)) return CY_ERR_PARAM;
    if (cy_init() != CY_OK) return CY_ERR_INIT;
    if (len > 0u) randombytes_buf(out, len);
    return CY_OK;
}

extern int crypto_hash_sha256(unsigned char *out, const unsigned char *in,
                             unsigned long long inlen);

int32_t cyzer_sha256(uint8_t *out, size_t out_len,
                     const uint8_t *in, size_t in_len) {
    if (out == NULL || out_len != 32u || !cy_valid_buf(in, in_len)) {
        return CY_ERR_PARAM;
    }
    if (cy_init() != CY_OK) return CY_ERR_INIT;
    return crypto_hash_sha256(out, in_len == 0u ? (const unsigned char *)"" : in,
                              (unsigned long long)in_len) == 0 ? CY_OK : CY_ERR_PARAM;
}

int32_t cyzer_argon2id(uint8_t *out, size_t out_len,
                       const uint8_t *pw, size_t pw_len,
                       const uint8_t *salt, size_t salt_len,
                       uint64_t opslimit, uint64_t memlimit) {
    if (!cy_valid_buf(out, out_len) || !cy_valid_buf(pw, pw_len) ||
        !cy_valid_buf(salt, salt_len)) {
        return CY_ERR_PARAM;
    }
    if (out_len < 16u || out_len > 64u || salt_len != CY_SALT_BYTES ||
        opslimit == 0u || memlimit == 0u) {
        return CY_ERR_PARAM;
    }
    if (cy_init() != CY_OK) return CY_ERR_INIT;
    const char *pass = pw_len == 0u ? "" : (const char *)pw;
    unsigned char *o = out;
    int rc = crypto_pwhash(o, (unsigned long long)out_len,
                           pass, (unsigned long long)pw_len,
                           salt,
                           (unsigned long long)opslimit, (size_t)memlimit,
                           CY_ALG_ARGON2ID13);
    return rc == 0 ? CY_OK : CY_ERR_PARAM;
}

int32_t cyzer_aead_seal(const uint8_t *plain, size_t plain_len,
                        const uint8_t *aad, size_t aad_len,
                        const uint8_t *nonce, size_t nonce_len,
                        const uint8_t *key, size_t key_len,
                        uint8_t *out, size_t out_len) {
    if (!cy_valid_buf(plain, plain_len) || !cy_valid_buf(aad, aad_len) ||
        nonce == NULL || nonce_len != CY_NONCE_BYTES || key == NULL ||
        key_len != CY_KEY_BYTES || out == NULL ||
        out_len != plain_len + CY_TAG_BYTES ||
        plain_len > SIZE_MAX - CY_TAG_BYTES) {
        return CY_ERR_PARAM;
    }
    if (cy_init() != CY_OK) return CY_ERR_INIT;
    unsigned long long clen = 0;
    int rc = crypto_aead_xchacha20poly1305_ietf_encrypt(
        out, &clen,
        plain, (unsigned long long)plain_len,
        aad_len == 0u ? NULL : aad, (unsigned long long)aad_len,
        NULL, nonce, key);
    if (rc != 0 || clen != (unsigned long long)out_len) {
        sodium_memzero(out, out_len);
        return CY_ERR_AUTH;
    }
    return CY_OK;
}

int32_t cyzer_aead_open(const uint8_t *ct, size_t ct_len,
                        const uint8_t *aad, size_t aad_len,
                        const uint8_t *nonce, size_t nonce_len,
                        const uint8_t *key, size_t key_len,
                        uint8_t *out, size_t out_len) {
    if (!cy_valid_buf(ct, ct_len) || !cy_valid_buf(aad, aad_len) ||
        nonce == NULL || nonce_len != CY_NONCE_BYTES || key == NULL ||
        key_len != CY_KEY_BYTES ||
        ct_len < CY_TAG_BYTES || out_len != ct_len - CY_TAG_BYTES ||
        !cy_valid_buf(out, out_len)) {
        return CY_ERR_PARAM;
    }
    if (cy_init() != CY_OK) return CY_ERR_INIT;
    unsigned long long mlen = 0;
    int rc = crypto_aead_xchacha20poly1305_ietf_decrypt(
        out_len == 0u ? NULL : out, &mlen, NULL,
        ct, (unsigned long long)ct_len,
        aad_len == 0u ? NULL : aad, (unsigned long long)aad_len,
        nonce, key);
    if (rc != 0) {
        if (out_len > 0u) sodium_memzero(out, out_len);
        return CY_ERR_AUTH;
    }
    return CY_OK;
}
