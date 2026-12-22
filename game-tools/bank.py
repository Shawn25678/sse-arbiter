# Reads the Arbiter's own sound bank with the game's FMOD library. The game
# folder is only read. Private use on this PC: never commit or release these.
#   python bank.py list            every event in his bank
#   python bank.py render <event> <seconds> <out.wav> [times]
import ctypes as C,os,sys
GAME=r'C:\Program Files (x86)\Steam\steamapps\common\Path of Exile 2'
os.add_dll_directory(GAME)
core=C.WinDLL(GAME+r'\fmod.dll');st=C.WinDLL(GAME+r'\fmodstudio.dll')
BANKS=['Master Bank.bank','Master Bank.strings.bank','PrecursorFlameSeedBoss.bank']
def ok(r,what):
    if r:raise SystemExit(f'{what}: FMOD error {r}')
def version():
    v=C.WinDLL('version');p=GAME+r'\fmodstudio.dll';n=v.GetFileVersionInfoSizeW(p,None);b=C.create_string_buffer(n);v.GetFileVersionInfoW(p,0,n,b)
    q=C.c_void_p();l=C.c_uint();v.VerQueryValueW(b,'\\',C.byref(q),C.byref(l));f=C.cast(q,C.POINTER(C.c_uint32))
    a,b_,c=f[2]&0xffff,f[3]>>16,f[3]&0xffff # stored as 0.major.minor.patch
    return a,b_,c
def start(out=None):
    a,b,c=version();hexv=int(f'{a:04d}{b:02d}{c:02d}',16)
    s=C.c_void_p();r=st.FMOD_Studio_System_Create(C.byref(s),C.c_uint(hexv));ok(r,f'create {a}.{b}.{c}')
    k=C.c_void_p();ok(st.FMOD_Studio_System_GetCoreSystem(s,C.byref(k)),'core')
    ok(core.FMOD_System_SetOutput(k,5 if out else 4),'output');ok(core.FMOD_System_SetSoftwareFormat(k,48000,3,0),'format')
    ok(st.FMOD_Studio_System_Initialize(s,512,4,3,C.c_char_p(out.encode()) if out else None),'init')
    banks=[]
    for n in BANKS:
        h=C.c_void_p();ok(st.FMOD_Studio_System_LoadBankFile(s,(GAME+'\\FMOD\\Desktop\\'+n).encode(),0,C.byref(h)),'load '+n);banks.append(h)
    return s,k,banks
def events(bank):
    n=C.c_int();ok(st.FMOD_Studio_Bank_GetEventCount(bank,C.byref(n)),'count');a=(C.c_void_p*n.value)();ok(st.FMOD_Studio_Bank_GetEventList(bank,a,n,C.byref(n)),'events');out={}
    for e in a[:n.value]:
        e=C.c_void_p(e);b=C.create_string_buffer(512);r=st.FMOD_Studio_EventDescription_GetPath(e,b,512,None);l=C.c_int();st.FMOD_Studio_EventDescription_GetLength(e,C.byref(l));o=C.c_int();st.FMOD_Studio_EventDescription_IsOneshot(e,C.byref(o))
        out[b.value.decode() if not r else f'?{r}:{len(out)}']=(e,l.value,o.value)
    return out
if __name__=='__main__':
    if sys.argv[1]=='list':
        s,k,b=start()
        for p,(e,l,o) in sorted(events(b[2]).items()):print(p,l,'oneshot' if o else 'loop')
    else:
        # Plays the event over and over in one run, so FMOD shuffles its takes.
        name,secs,out=sys.argv[2],float(sys.argv[3]),sys.argv[4];takes=int(sys.argv[5]) if len(sys.argv)>5 else 1
        s,k,b=start(out);ev=next(v for p,v in events(b[2]).items() if p.lower().endswith(name.lower()))[0]
        ok(st.FMOD_Studio_EventDescription_LoadSampleData(ev),'samples');ok(st.FMOD_Studio_System_FlushSampleLoading(s),'flush')
        for _ in range(takes):
            i=C.c_void_p();ok(st.FMOD_Studio_EventDescription_CreateInstance(ev,C.byref(i)),'instance');ok(st.FMOD_Studio_EventInstance_Start(i),'start');st.FMOD_Studio_EventInstance_Release(i)
            for _ in range(int(secs*48000/512)):ok(st.FMOD_Studio_System_Update(s),'update')
        st.FMOD_Studio_System_Release(s)
