/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b94b8
// Name: nsl::DBDispatcher::dispatch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBDispatcher.cpp:18
// Evidence: ev_62faca4d1cdec44f82f66694d9f97b28223d9e20c91c8175c40def7208e5d408
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void dispatch(DBDispatcher * this, Message * pMsg) */

void __thiscall nsl::DBDispatcher::dispatch(DBDispatcher *this,Message *pMsg)

{
  Message *pMessage;
  IDBHandler *pIVar1;
  TraceLog *pTVar2;
  CommonDataPool *this_00;
  CMsgCell *this_01;
  INTERNALMSG_HEADER *pIVar3;
  WorkThread *this_02;
  int in_GS_OFFSET;
  int iVar4;
  INTERNALMSG_SERVICE_UNAVAILABLE local_54;
  code *local_30;
  int local_2c;
  CMsgCell *local_28;
  int local_24;
  int local_20;
  LPDBTR_HEADER local_1c;
  int local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: CMsgCell * pCell@[???]
                       Unresolved local var: int dbtrid@[???]
                       Unresolved local var: int dbid@[???]
                       Unresolved local var: LPDBTR_HEADER pDbTr@[???]
                       Unresolved local var: DWORD ret@[???]
                       Unresolved local var: DBHandlerFunc handle@[???] */
  local_28 = Message::getCellFromMessage(pMsg);
  local_1c = CMsgCell::GetDBTr(local_28);
  local_24 = local_1c->dbtrId;
  local_20 = local_1c->dbId;
  local_18 = 0;
  pIVar1 = IHandlers::getDBHandler(&pApp->super_IHandlers,local_20);
  (*(pIVar1->super_IHandler)._vptr_IHandler[3])(&local_30,pIVar1,local_24);
  if (local_30 == (code *)0x0) {
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,7,&DAT_081624b8,local_24);
  }
  else {
    pIVar1 = IHandlers::getDBHandler(&pApp->super_IHandlers,local_20);
    if (((uint)local_30 & 1) != 0) {
      local_30 = *(code **)(local_30 +
                           *(int *)((int)&(pIVar1->super_IHandler)._vptr_IHandler + local_2c) + -1);
    }
    local_18 = (*local_30)((int)&(pIVar1->super_IHandler)._vptr_IHandler + local_2c,local_28);
    if (local_18 != 0) {
      pTVar2 = G_TraceLog();
      iVar4 = local_24;
      TraceLog::sysLog(pTVar2,7,&DAT_0816247c,local_24);
      if (local_18 == 2) {
                    /* Unresolved local var: INTERNALMSG_SERVICE_UNAVAILABLE
                       internalMsgServiceUnavailable@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
        pTVar2 = G_TraceLog();
        TraceLog::sysLog(pTVar2,7,&DAT_0816249e,iVar4);
        INTERNALMSG_SERVICE_UNAVAILABLE::INTERNALMSG_SERVICE_UNAVAILABLE(&local_54);
        local_54.reason = 2;
        this_00 = DataPools::getCommonDataPool(&pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        local_14 = CommonDataPool::createMessage(this_00,1);
        local_10 = Message::getCellFromMessage(local_14);
        CMsgCell::operator<<(local_10,&local_54.super_INTERNALMSG_HEADER);
        pMessage = local_14;
        this_01 = Message::getCellFromMessage(local_14);
        pIVar3 = CMsgCell::GetInternalMsg(this_01);
        this_02 = Threads::getWorkThread(&pApp->super_Threads,pIVar3->workIndex);
        WorkThread::PushTransaction(this_02,&pMessage->super_IMessageStruct);
      }
    }
  }
  return;
}

// Address: 0x80b96a4
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBDispatcher.cpp:64
// Evidence: ev_efa20509b34ee9dd23eaf80e498a10083e9732b01f90ba2609bc64b8efd2fe63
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

// Address: 0x80b9766
// Name: _GLOBAL__I__ZN3nsl12DBDispatcher8dispatchEPNS_7MessageE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBDispatcher.cpp:64
// Evidence: ev_d7482ddf60e40a10a7303e2a643a6a76c194218b06743f1a5c32df7a60a696f7
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl12DBDispatcher8dispatchEPNS_7MessageE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

