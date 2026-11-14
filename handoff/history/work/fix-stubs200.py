from pathlib import Path

workspace = Path(__file__).resolve().parents[1]
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
path = board / 'package/BootStubs.c'
text = path.read_text()
obsolete = '''int armcpu_spi_mask(unsigned int spi, int mask)
{
	(void)spi; (void)mask;
	return (int)0xe00002c7;
}
'''
assert text.count(obsolete) == 1
text = text.replace(obsolete, '/* armcpu_spi_mask is supplied by the complete upstream ArmCpu driver. */\n')
path.write_text(text)
(workspace / 'work/gpu200/sources/BootStubs.c').write_text(text)
print('Removed obsolete SPI mask stub; full upstream ArmCpu owns masking', flush=True)
