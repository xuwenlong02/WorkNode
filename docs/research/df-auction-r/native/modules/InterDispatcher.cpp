/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b9964
// Name: nsl::InterDispatcher::dispatch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/InterDispatcher.cpp:16
// Evidence: ev_bf153ff13e7d38b4a5bfd128b789f6303654b135d05b5e6f8659eb8241257b90
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool dispatch(InterDispatcher * this, Message * msg) */

bool __thiscall nsl::InterDispatcher::dispatch(InterDispatcher *this,Message *msg)

{
  bool bVar1;
  IInterHandler *pIVar2;
  char *pcVar3;
  TraceLog *pTVar4;
  code *local_2c;
  int local_28;
  CMsgCell *local_24;
  INTERNALMSG_HEADER *local_20;
  DWORD local_1c;
  DWORD local_18;
  int local_14;
  IInterHandler *local_10;
  
                    /* Unresolved local var: CMsgCell * pMsg@[???]
                       Unresolved local var: INTERNALMSG_HEADER * pInternalMsgHeader@[???]
                       Unresolved local var: int nProtoId@[???]
                       Unresolved local var: int nCategory@[???]
                       Unresolved local var: DWORD ret@[???]
                       Unresolved local var: IInterHandler * pInterHandler@[???] */
  local_24 = Message::getCellFromMessage(msg);
  local_20 = CMsgCell::GetInternalMsg(local_24);
  local_1c = INTERNALMSG_HEADER::getInternalMsgID(local_20);
  local_18 = INTERNALMSG_HEADER::getCategory(local_20);
  local_14 = 0;
  local_10 = IHandlers::getInterHandler(&pApp->super_IHandlers,local_18);
  if (local_10 == (IInterHandler *)0x0) {
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,7,"InterDispatcher : category : %d",local_18);
    bVar1 = false;
  }
  else {
                    /* Unresolved local var: interFuncType handle@[???] */
    (*(local_10->super_IHandler)._vptr_IHandler[3])(&local_2c,local_10,local_1c);
    if (local_2c == (code *)0x0) {
      pTVar4 = G_TraceLog();
      TraceLog::sysLog(pTVar4,7,
                       "InterDispatcher : can\'t find handler for category: %d, protocol : %d.",
                       local_18,local_1c);
      bVar1 = false;
    }
    else {
      pIVar2 = IHandlers::getInterHandler(&pApp->super_IHandlers,local_18);
      if (((uint)local_2c & 1) != 0) {
        local_2c = *(code **)(local_2c +
                             *(int *)((int)&(pIVar2->super_IHandler)._vptr_IHandler + local_28) + -1
                             );
      }
      local_14 = (*local_2c)((int)&(pIVar2->super_IHandler)._vptr_IHandler + local_28,local_24);
      if (local_14 == 0) {
        bVar1 = true;
      }
      else {
        pcVar3 = GetErrorStr(local_14);
        pTVar4 = G_TraceLog();
        TraceLog::sysLog(pTVar4,7,"InterDispatcher : protocol: %d , Error: %s",local_1c,pcVar3);
        bVar1 = false;
      }
    }
  }
  return bVar1;
}

// Address: 0x80b9aff
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/InterDispatcher.cpp:68
// Evidence: ev_8b48a1676cc7330e0e68a2c55f7735f476dbf76658905258f1fc027d2b7c4b63
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80b9bc1
// Name: _GLOBAL__I__ZN3nsl15InterDispatcher8dispatchEPNS_7MessageE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/InterDispatcher.cpp:68
// Evidence: ev_ad86585fd2835c755a401800909bceb53d0aa04d0f7da94de45fac5028241a29
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl15InterDispatcher8dispatchEPNS_7MessageE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

