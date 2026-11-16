/* Feeds the input to every file-info reader in upstream's order (include/fmt-types.h), the same
 * walk as file_info_get() in schism/dmoz.c. The module, sample and instrument browsers run it on
 * every file they list (dmoz_filter_ext_data / dmoz_fill_ext_data), before the user opens one, and
 * song_load_instrument_ex() runs it before loading an instrument. Eight formats (mt2, ntk, med, mf,
 * edl, liq, ams, f2r) are parsed only here; the other readers are separate code from the loaders.
 * upstream's read_info_funcs table is static to dmoz.c, so it is rebuilt here from the same list. */
#include "headers.h"
#include "fmt.h"
#include "slurp.h"
#include "dmoz.h"
#include "util.h"
#include "str.h"
#include "mem.h"
#include "fuzz_common.h"

#define READ_INFO(t) fmt_##t##_read_info,
static const fmt_read_info_func read_info_funcs[] = {
#include "fmt-types.h"
	NULL,
};

/* The startup calls upstream's main() makes before loading anything (see fuzz_common.h). */
int LLVMFuzzerInitialize(SCHISM_UNUSED int *argc, SCHISM_UNUSED char ***argv)
{
	fuzz_startup();
	return 0;
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
	slurp_t s;
	dmoz_file_t file;
	const fmt_read_info_func *func;

	/* file_info_get() returns FINF_EMPTY for a zero-byte file without reading it */
	if (size == 0)
		return -1;

	if (slurp_memstream(&s, data, size) < 0)
		return 0;

	fuzz_unpack(&s);

	/* a fresh entry per input, as dmoz_add_file() callocs it; file_info_get() then sets these */
	memset(&file, 0, sizeof(file));
	file.filesize = size;
	file.smp_defvol = 64;
	file.smp_gblvol = 64;

	for (func = read_info_funcs; *func; func++) {
		slurp_rewind(&s);
		if ((*func)(&file, &s)) {
			if (file.artist)
				str_trim(file.artist);
			if (file.title == NULL)
				file.title = str_dup("");
			str_trim(file.title);
			break;
		}
	}
	unslurp(&s);

	/* what free_file() in schism/dmoz.c frees */
	if (file.smp_filename != file.base && file.smp_filename != file.title)
		free(file.smp_filename);
	free(file.artist);
	free(file.title);
	return 0;
}
