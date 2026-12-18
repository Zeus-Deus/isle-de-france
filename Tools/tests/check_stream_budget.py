"""The relay player can relieve backpressure without modifying GI or main-game quality."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
web=root/'Tools/relay';source=(root/'Source/Morne/SurveyRelay.cpp').read_text()
game=(web/'game.yaml').read_text();plain=(root/'play.sh').read_text()
assert '-LemuriaBudget' in game and 'r.OneFrameThreadLag 0' in game, 'no bounded interactive stream profile'
assert 'r.RayTracing.NonBlockingPipelineCreation 0' in game and 'PlayRelayAuto' not in game
assert 'LemuriaBudget' not in plain and 'LemuriaBudget' not in (root/'Source/Morne/BeachRecorder.cpp').read_text()
assert 'FStreamPacing' in source and 'r.ScreenPercentage' in source
assert 'W.StreamMix && FParse::Param(FCommandLine::Get(),TEXT("LemuriaBudget"))' in source
assert 'Sample(' in source and 'FPlatformTime::Seconds()' in source
assert 'WriteGPUFence(' in source and 'NumPendingWriteCommands.GetValue()' in source and '->Poll()' in source, 'offscreen GPU completion is not measured'
assert 'Pace.Budget(' in source and 'TEXT("RenderOffscreen")' in source
assert not any(k in source for k in ('->Wait(', 'BlockUntilGPUIdle(', 'FlushRenderingCommands(', 'ReadPixels(')), 'do not block the pawn or read the framebuffer twice'
assert not any(k in game for k in ('r.Lumen.DiffuseIndirect.Allow 0','r.RayTracing 0','r.Shadow.Virtual.Enable 0'))
print('Adaptive internal resolution applies only to opted-in live play; fixed captures and West Shore unchanged.')
