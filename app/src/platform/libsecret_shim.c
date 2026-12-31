/*
 * Narrow C11 shim bridging Cyzer Gen to the freedesktop Secret Service through
 * libsecret-1 (GLib). No development headers are required: only the stable
 * public ABI declarations needed here are given below.
 *
 * The store key is a 64-character lowercase hex string stored under:
 *   schema:    org.cyzer.gen
 *   attribute: key = store-key-v1
 *   collection: default (libsecret's NULL/default collection)
 *
 * Status codes:
 *   0  ok
 *   1  not found (lookup) / no entry (delete)
 *  -1  service unavailable or failure
 *  -2  invalid argument / output buffer too small
 */

#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef int gboolean;
typedef char gchar;
typedef void *gpointer;

typedef enum {
    SECRET_SCHEMA_NONE = 0
} SecretSchemaFlags;

typedef enum {
    SECRET_SCHEMA_ATTRIBUTE_STRING = 0,
    SECRET_SCHEMA_ATTRIBUTE_INTEGER = 1,
    SECRET_SCHEMA_ATTRIBUTE_BOOLEAN = 2
} SecretSchemaAttributeType;

typedef struct {
    const gchar *name;
    SecretSchemaFlags flags;
    struct {
        const gchar *name;
        SecretSchemaAttributeType type;
    } attributes[32];
    /* libsecret 0.21 secret_schema_ref() updates this field atomically. */
    int ref_count;
} SecretSchema;

extern gboolean secret_password_store_sync(const SecretSchema *schema,
                                           const gchar *collection,
                                           const gchar *label,
                                           const gchar *password,
                                           void *cancellable, void *error, ...);
extern gchar *secret_password_lookup_sync(const SecretSchema *schema,
                                          void *cancellable, void *error, ...);
extern gboolean secret_password_clear_sync(const SecretSchema *schema,
                                           void *cancellable, void *error, ...);
extern void g_free(gpointer mem);

#define CY_KEY_HEX_LEN 64u
#define CY_ERR_UNAVAILABLE (-1)
#define CY_ERR_PARAM (-2)

/* Mutable: libsecret increments ref_count through the schema pointer. */
static SecretSchema CY_SCHEMA = {
    "org.cyzer.gen",
    SECRET_SCHEMA_NONE,
    {
        { "key", SECRET_SCHEMA_ATTRIBUTE_STRING },
        { NULL, SECRET_SCHEMA_ATTRIBUTE_STRING }
    },
    0
};

int32_t cyzer_secret_store(const uint8_t *hex, size_t hex_len) {
    if (hex == NULL || hex_len != CY_KEY_HEX_LEN) return CY_ERR_PARAM;
    char buf[CY_KEY_HEX_LEN + 1u];
    memcpy(buf, hex, CY_KEY_HEX_LEN);
    buf[CY_KEY_HEX_LEN] = '\0';
    gboolean ok = secret_password_store_sync(
        &CY_SCHEMA, NULL, "Cyzer Gen local storage key", buf,
        NULL, NULL, "key", "store-key-v1", NULL);
    return ok ? 0 : CY_ERR_UNAVAILABLE;
}

int32_t cyzer_secret_lookup(uint8_t *out, size_t out_len) {
    if (out == NULL || out_len < CY_KEY_HEX_LEN + 1u) return CY_ERR_PARAM;
    gchar *pw = secret_password_lookup_sync(
        &CY_SCHEMA, NULL, NULL, "key", "store-key-v1", NULL);
    if (pw == NULL) return 1; /* not found or no service */
    size_t n = strlen(pw);
    if (n != CY_KEY_HEX_LEN) {
        g_free(pw);
        return CY_ERR_PARAM;
    }
    memcpy(out, pw, CY_KEY_HEX_LEN);
    g_free(pw);
    return 0;
}

int32_t cyzer_secret_delete(void) {
    gboolean ok = secret_password_clear_sync(
        &CY_SCHEMA, NULL, NULL, "key", "store-key-v1", NULL);
    return ok ? 0 : CY_ERR_UNAVAILABLE;
}
