from pathlib import Path
C=Path(__file__).resolve().parents[1]
s=(C/'work/pack176.py').read_text().replace('work/wifi176','work/wifi178').replace('PASS176','PASS178')
s=s.replace("b'GTSWIFI176',","b'GTSWIFI176',b'GTSWIFI178',b'GTSGMU177',")
exec(compile(s,__file__,'exec'))
