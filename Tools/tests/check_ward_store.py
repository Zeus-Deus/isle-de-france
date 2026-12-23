"""An exchange on its own must survive, even when the coast card is empty."""
from pathlib import Path
src=(Path(__file__).resolve().parents[2]/'Source/Morne/Fieldwork.cpp').read_text()
writer=src.split('FString SaveData(',1)[1].split('bool ParseHex32(',1)[0]
reader=src.split('bool ParseSaveData(',1)[1].split('Result=Story;',1)[0]
assert 'Story.WardBits()' in writer and 'LeMorne/7' in reader,'the ward visit is never written'
assert 'Ward?7:Strand?6:City?5:Story.Margin.Bits()?4:3' in writer
assert writer.index('Story.Margin.Bits());')<writer.index('City);')<writer.index('Strand);')<writer.index('Ward);')
assert all('LeMorne/'+n in reader for n in ('2','3','4','5','6'))
assert 'Parts.Num()==10' in reader and 'uint32 Values[9]={}' in reader
assert 'Ward && !Values[7]' in reader and 'Values[7] && !Story.RestoreWard' in reader
assert 'Parts[I].Len()>5' in reader and 'Story.RestoreWard(Values[7])' in reader
assert 'Story.RestoreCity(Values[5])' in reader and 'Story.Margin.Restore(Values[4])' in reader
assert 'Story.Margin.RestoreStrand(Values[6])' in reader
assert reader.index('Story.RestoreSaved')<reader.index('Story.RestoreCity')<reader.index('Story.RestoreWard')
assert 'FCrc::StrCrc32(*Head)' in writer and 'FCrc::StrCrc32(*Data.LeftChop(9))' in reader
print('Ward visit has a bounded trailing word; test this with and without a shore exchange in a new game.')
