"""Linux: watch a real field book through Noémie's first answer and frame A.

Use a new, private game and an empty test slot. Pass the PlayRelay directory,
seat directory and the slot's absolute .logbook path. This test never writes
or repairs the file. Polling its final contents can miss a remove/rename gap.
"""
import asyncio
import ctypes
import os
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_dispatch_mcp
import check_field_mcp


# Linux inotify: watch the directory, not the inode that gets replaced.
CLOSE_WRITE,MOVED_FROM,MOVED_TO,CREATE,DELETE=8,64,128,256,512
EVENT=struct.Struct('iIII')


def changes(fd,watch,book):
    seen=[]
    while True:
        try:data=os.read(fd,65536)
        except BlockingIOError:return seen
        assert data
        pos=0
        while pos<len(data):
            target,mask,cookie,size=EVENT.unpack_from(data,pos)
            pos+=EVENT.size
            assert target==watch and size and pos+size<=len(data),'incomplete directory watch'
            name=os.fsdecode(data[pos:pos+size].split(b'\0',1)[0]);pos+=size
            if name==book.name:seen.append(mask)


def earned(book,photos):
    assert book.is_file() and book.resolve()==book and book.stat().st_nlink==1
    head,crc=book.read_text(encoding='ascii').rsplit(':',1)
    assert crc=='%08x'%zlib.crc32(head.encode('utf-32le'))
    assert head.split(':')==['LeMorne/3',str(photos),'0','0','1'],head


async def test(code,seat,book):
    assert book.is_absolute() and book.resolve()==book and book.suffix=='.logbook'
    assert not book.exists() and not book.with_suffix('.logbook.new').exists()
    libc=ctypes.CDLL(None,use_errno=True)
    fd=libc.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
    if fd<0:raise OSError(ctypes.get_errno(),'inotify_init1')
    try:
        watch=libc.inotify_add_watch(fd,os.fsencode(book.parent),CREATE|DELETE|CLOSE_WRITE|MOVED_FROM|MOVED_TO)
        if watch<0:raise OSError(ctypes.get_errno(),'inotify_add_watch')
        await check_dispatch_mcp.test(code,seat,False)
        earned(book,0)
        assert changes(fd,watch,book)==[MOVED_TO], 'first publication was not a rename'
        await check_field_mcp.test(code,seat)
        earned(book,1)
        events=changes(fd,watch,book)
        assert events==[MOVED_TO],('logbook must stay in place until the next complete entry',events)
        print('Noémie’s answer survived frame A. Both saves arrived by rename without a gap.')
    finally:os.close(fd)


if __name__=='__main__':asyncio.run(test(*map(Path,sys.argv[1:])))
