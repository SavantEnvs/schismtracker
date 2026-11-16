/* Shared by the three harnesses: the startup calls upstream's main() makes for the loaders
 * (schism/main.c), and the unpacking slurp() applies to every file it opens (schism/slurp.c), so a
 * fuzz input reaches the loaders the same way a file opened in Schism Tracker does. */
#ifndef MAYHEM_FUZZ_COMMON_H
#define MAYHEM_FUZZ_COMMON_H

#include "headers.h"
#include "fmt.h"
#include "slurp.h"
#include "timer.h"

/* build.sh's Dockerfile installs every codec; a configure that silently dropped one would leave
 * its unpacker (or the FLAC sample loader) unfuzzed, so refuse to build instead. */
#if !defined(USE_FLAC) || !defined(USE_ZLIB) || !defined(USE_BZIP2) || !defined(USE_LZMA) || !defined(USE_ZSTD)
# error "configure did not enable FLAC/zlib/bzip2/lzma/zstd; the harnesses need all of them"
#endif

static void fuzz_startup(void)
{
	/* the song code reads timer_ticks() */
	SCHISM_RUNTIME_ASSERT(timer_init(), "need timers");
	/* same order and calls as schism/main.c; the libraries are dlopen'ed, so check they loaded */
	SCHISM_RUNTIME_ASSERT(flac_init(), "need libFLAC");
	SCHISM_RUNTIME_ASSERT(gzip_init() == 0, "need zlib");
	SCHISM_RUNTIME_ASSERT(bzip2_init() == 0, "need libbz2");
	SCHISM_RUNTIME_ASSERT(xz_init() == 0, "need liblzma");
	SCHISM_RUNTIME_ASSERT(zstd_init() == 0, "need libzstd");
}

/* The tail of upstream's slurp(): gzip, bzip2, xz and zstd unpacking, then MMCMP. */
static void fuzz_unpack(slurp_t *s)
{
	uint8_t *mmdata;
	size_t mmlen;

	slurp_gzip(s);
	slurp_rewind(s);
	slurp_bzip2(s);
	slurp_rewind(s);
	slurp_xz(s);
	slurp_rewind(s);
	slurp_zstd(s);
	slurp_rewind(s);

	if (mmcmp_unpack(s, &mmdata, &mmlen)) {
		unslurp(s);
		slurp_memstream_free(s, mmdata, mmlen);
	}

	slurp_rewind(s);
}

#endif
