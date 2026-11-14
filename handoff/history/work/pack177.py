from pathlib import Path
C=Path(__file__).resolve().parents[1]
s=(C/'work/pack176.py').read_text().replace('work/wifi176','work/wifi-gpu177').replace('PASS176','PASS177')
s=s.replace("b'GTSWIFI176',","b'GTSWIFI176',b'GTSWIFI177',b'GTSGMU177',")
exec(compile(s,__file__,'exec'))
