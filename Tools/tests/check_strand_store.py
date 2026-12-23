"""Preserve all earlier book encodings unless the visitor actually makes a wrack note."""
from pathlib import Path
source=(Path(__file__).resolve().parents[2]/'Source/Morne/Fieldwork.cpp').read_text()
writer=source.split('FString SaveData(',1)[1].split('bool ParseHex32(',1)[0]
reader=source.split('bool ParseSaveData(',1)[1].split('Result=Story;',1)[0]
assert 'StrandBits()' in writer and 'LeMorne/6' in reader, 'the note is lost on the first cold launch'
assert 'Strand?6:City?5:Story.Margin.Bits()?4:3' in writer
assert all('LeMorne/'+n in reader for n in ('2','3','4','5'))
assert 'Parts.Num()==9' in reader and 'uint32 Values[9]={}' in reader
assert 'Strand && !Values[6]' in reader and 'Values[6] && !Story.Margin.RestoreStrand' in reader
assert 'Parts[I].Len()>5' in reader and 'Story.Margin.RestoreStrand(Values[6])' in reader
assert 'Story.RestoreCity(Values[5])' in reader and 'Story.Margin.Restore(Values[4])' in reader
assert 'FCrc::StrCrc32(*Head)' in writer and 'FCrc::StrCrc32(*Data.LeftChop(9))' in reader
assert 'if(!AllowSave)return' in source
print('Strand channel has its own bounded slot. Check the actual book and reply after a restart.')
