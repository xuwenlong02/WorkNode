/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80adb88
// Name: nsl::TCPDispatcher::dispatch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPDispatcher.cpp:18
// Evidence: ev_e4b66308a41c0ab33be6fd9abee21bcb778a628ad7c0b1013b5e7c8611e0360f
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool dispatch(TCPDispatcher * this, TCPUser * u, Message * msg) */

bool __thiscall nsl::TCPDispatcher::dispatch(TCPDispatcher *this,TCPUser *u,Message *msg)

{
  byte bVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  bool bVar5;
  INetWorkHandler *pIVar6;
  TraceLog *pTVar7;
  uchar *puVar8;
  byte *pbVar9;
  code *local_3c;
  int local_38;
  CMsgCell *local_34;
  PACKET_HEADER *local_30;
  DWORD local_2c;
  DWORD local_28;
  int local_24;
  INetWorkHandler *local_20;
  
                    /* Unresolved local var: CMsgCell * pMsg@[???]
                       Unresolved local var: LPPACKET_HEADER pPCK@[???]
                       Unresolved local var: int nProtoID@[???]
                       Unresolved local var: int nCategory@[???]
                       Unresolved local var: DWORD ret@[???]
                       Unresolved local var: INetWorkHandler * netWorkHandler@[???] */
  local_34 = Message::getCellFromMessage(msg);
  local_30 = CMsgCell::GetPacket(local_34);
  local_2c = PACKET_HEADER::getPacketID(local_30);
  local_28 = PACKET_HEADER::getCategory(local_30);
  local_24 = 0;
  TCPUser::setLastAccessTime(u);
  if ((local_28 == 0xffffffff) && (local_2c == 0)) {
    bVar5 = false;
  }
  else if (((int)local_28 < 0) || (this->MaxCategory <= (int)local_28)) {
    bVar5 = true;
  }
  else {
    local_20 = IHandlers::getNetWorkHandler(&pApp->super_IHandlers,local_28);
    if (local_20 == (INetWorkHandler *)0x0) {
      puVar8 = TCPSocket::getPeerAdrs(u->pSock_);
      bVar1 = puVar8[3];
      puVar8 = TCPSocket::getPeerAdrs(u->pSock_);
      bVar2 = puVar8[2];
      puVar8 = TCPSocket::getPeerAdrs(u->pSock_);
      bVar3 = puVar8[1];
      pbVar9 = TCPSocket::getPeerAdrs(u->pSock_);
      bVar4 = *pbVar9;
      pTVar7 = G_TraceLog();
      TraceLog::sysLog(pTVar7,7,&DAT_08160754,local_28,(uint)bVar4,(uint)bVar3,(uint)bVar2,
                       (uint)bVar1);
      bVar5 = true;
    }
    else {
                    /* Unresolved local var: networkFuncType handle@[???] */
      (*(local_20->super_IHandler)._vptr_IHandler[3])(&local_3c,local_20,local_2c);
      if (local_3c == (code *)0x0) {
        pTVar7 = G_TraceLog();
        TraceLog::sysLog(pTVar7,7,
                         "TCP : could not find handler for Category :\'%d\' Protocol: \'%d\'.",
                         local_28,local_2c);
        bVar5 = true;
      }
      else {
        pIVar6 = IHandlers::getNetWorkHandler(&pApp->super_IHandlers,local_28);
        if (((uint)local_3c & 1) != 0) {
          local_3c = *(code **)(local_3c +
                               *(int *)((int)&(pIVar6->super_IHandler)._vptr_IHandler + local_38) +
                               -1);
        }
        local_24 = (*local_3c)((int)&(pIVar6->super_IHandler)._vptr_IHandler + local_38,local_34,u);
        if (local_24 == 0) {
          bVar5 = false;
        }
        else {
          pTVar7 = G_TraceLog();
          TraceLog::sysLog(pTVar7,7,&DAT_081606e4,local_2c,local_24);
          bVar5 = true;
        }
      }
    }
  }
  return bVar5;
}

// Address: 0x80addd8
// Name: nsl::TCPDispatcher::SetMaxCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPDispatcher.cpp:112
// Evidence: ev_361f624548fca246a032060af241400a9fde5bf4b6436c7737a34aef7f522b5d
/* DWARF original prototype: void SetMaxCategory(TCPDispatcher * this, int Category) */

void __thiscall nsl::TCPDispatcher::SetMaxCategory(TCPDispatcher *this,int Category)

{
  this->MaxCategory = Category;
  return;
}

// Address: 0x80adde6
// Name: nsl::TCPDispatcher::SetNullSessionHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPDispatcher.cpp:117
// Evidence: ev_4ed86aedb71d1defa328813154f72977c798cc556ea82a47a27e76ef57121b9a
/* DWARF original prototype: void SetNullSessionHandler(TCPDispatcher * this, NullSessionHandler *
   handler) */

void __thiscall
nsl::TCPDispatcher::SetNullSessionHandler(TCPDispatcher *this,NullSessionHandler *handler)

{
  this->NullHandler = handler;
  return;
}

// Address: 0x80addf4
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPDispatcher.cpp:121
// Evidence: ev_9da47b4d33bd3d822cfcba7ea73e8ff16da9cfb56fefa43a1982ac8b5423199c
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

// Address: 0x80adeb6
// Name: _GLOBAL__I__ZN3nsl13TCPDispatcher8dispatchEPNS_7TCPUserEPNS_7MessageE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPDispatcher.cpp:121
// Evidence: ev_4922a947f972cbbc9df8b3640fde8843d97c1ae4580e18421c56e7b0c6a00feb
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl13TCPDispatcher8dispatchEPNS_7TCPUserEPNS_7MessageE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

