#ifndef INFAL_EMBED_H
#define INFAL_EMBED_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Returns static null-terminated Infal version string (do NOT free). */
const char* infal_embed_version(void);

/** Compiles `.infal` source code; returns newly allocated JSON string (free with infal_embed_free_string). */
char* infal_embed_compile_source(const char* source, const char* file_name);

/** Compiles an `.infal` file from disk; returns newly allocated JSON string. */
char* infal_embed_compile_file(const char* file_path);

/** Invokes an exported function on a compiled module handle with JSON object/array args; returns JSON string. */
char* infal_embed_call(uint64_t handle, const char* export_name, const char* args_json, const char* sandbox_dir);

/** Releases a compiled module handle (returns 1 if freed, 0 if unknown). */
int32_t infal_embed_free_handle(uint64_t handle);

/** Frees any JSON string returned by infal_embed_* functions. */
void infal_embed_free_string(char* ptr);

#ifdef __cplusplus
}
#endif

#endif /* INFAL_EMBED_H */
