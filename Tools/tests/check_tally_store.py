"""Commit the visit on its own turn, not at the next successful exposure."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'Source/Morne'
source=(root/'Fieldwork.cpp').read_text()
writer=source.split('FString SaveData(',1)[1].split('bool ParseHex32(',1)[0]
reader=source.split('bool ParseSaveData(',1)[1].split('Result=Story;',1)[0]
assert 'CityBits()' in writer and 'LeMorne/5' in reader,'a night at the intake is lost at restart'
assert 'Story.RestoreCity(' in reader and reader.index('Story.RestoreSaved')<reader.index('Story.RestoreCity(')
assert 'Story.Margin.Restore(' in reader and all('LeMorne/'+n in reader for n in ('2','3','4'))
assert 'FCrc::StrCrc32(*Head)' in writer and 'FCrc::StrCrc32(*Data.LeftChop(9))' in reader
assert 'AllowSave=false' in source and 'if(!AllowSave)return' in source
print('City persistence uses bounded slots, with the original checksum and old readers. Exercise both channels across a cold game.')
