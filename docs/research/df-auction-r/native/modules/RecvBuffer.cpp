/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80ba194
// Name: nsl::RecvBuffer::RecvBuffer
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:17
// Evidence: ev_b635fa659fb9c06360954d1244479bb06adad0ce557ea1a28155b160f5a53b07
/* DWARF original prototype: void RecvBuffer(RecvBuffer * this, int queueSize, int maxPacketSize) */

void __thiscall nsl::RecvBuffer::RecvBuffer(RecvBuffer *this,int queueSize,int maxPacketSize)

{
  char *pcVar1;
  
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::deque(&this->mRecvMsgs);
  this->mFrontIdx = 0;
  this->mRearIdx = 0;
  this->mParseIdx = 0;
  this->mParseStatus = 0;
                    /* try { // try from 080ba1d8 to 080ba1dc has its CatchHandler @ 080ba23d */
  pcVar1 = operator_new__(queueSize);
  this->mQueue = pcVar1;
  this->mQueueSize = queueSize;
  if (this->mQueueSize <= maxPacketSize) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("mQueueSize > maxPacketSize && \"Queue size smaller than MAX_PACKET\"",
                  "RecvBuffer.cpp",0x16,"nsl::RecvBuffer::RecvBuffer(int, int)");
  }
  this->mPartialQueueSize = this->mQueueSize - maxPacketSize;
  this->mMaxPacketSize = maxPacketSize;
  return;
}

// Address: 0x80ba25c
// Name: nsl::RecvBuffer::~RecvBuffer
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:27
// Evidence: ev_121ccd614ada077a84c96a793c308c81ab81f3d1b89204608189920b1788a7c3
/* DWARF original prototype: void ~RecvBuffer(RecvBuffer * this, int __in_chrg) */

void __thiscall nsl::RecvBuffer::~RecvBuffer(RecvBuffer *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  if (this->mQueue != (char *)0x0) {
    operator_delete__(this->mQueue);
  }
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::~deque
            (&this->mRecvMsgs,in_stack_ffffffe8);
  return;
}

// Address: 0x80ba288
// Name: nsl::RecvBuffer::IsEmpty
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:33
// Evidence: ev_d12f7ade567dd47edcd45a244a97c1e57de383968e979cb5e26325a227fc5766
/* DWARF original prototype: bool IsEmpty(RecvBuffer * this) */

bool __thiscall nsl::RecvBuffer::IsEmpty(RecvBuffer *this)

{
  return this->mFrontIdx == this->mRearIdx;
}

// Address: 0x80ba2aa
// Name: nsl::RecvBuffer::IsFull
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:44
// Evidence: ev_db03b9e15b6d9b7465470ca819780ec4b4e0be785d90fd43313f92b16b7ca5ff
/* DWARF original prototype: bool IsFull(RecvBuffer * this) */

bool __thiscall nsl::RecvBuffer::IsFull(RecvBuffer *this)

{
  bool bVar1;
  
  if (((this->mFrontIdx == 0) && (this->mPartialQueueSize < this->mParseIdx)) ||
     (this->mFrontIdx - this->mRearIdx == 1)) {
    bVar1 = true;
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80ba2ec
// Name: nsl::RecvBuffer::AvailableSize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:52
// Evidence: ev_8958f3a9a3ab2080478a8282cc6ad8a0c6836c71c42e026743244a45afcdf38c
/* DWARF original prototype: int AvailableSize(RecvBuffer * this) */

int __thiscall nsl::RecvBuffer::AvailableSize(RecvBuffer *this)

{
  bool bVar1;
  int iVar2;
  
  bVar1 = IsFull(this);
  if (bVar1) {
    ClearUsedMsgs(this);
  }
  else {
    if (this->mRearIdx < this->mPartialQueueSize) {
      if (this->mRearIdx < this->mFrontIdx) {
        return (this->mFrontIdx - this->mRearIdx) + -1;
      }
      return this->mPartialQueueSize - this->mRearIdx;
    }
    if (this->mParseStatus == 0) {
      return (this->mParseIdx - this->mRearIdx) + 0x12;
    }
    if (this->mParseStatus == 1) {
                    /* Unresolved local var: LPPACKET_HEADER pHeader@[???]
                       Unresolved local var: int msgSize@[???] */
      iVar2 = PACKET_HEADER::getSize((PACKET_HEADER *)(this->mQueue + this->mParseIdx));
      if (this->mRearIdx < this->mParseIdx) {
                    /* WARNING: Subroutine does not return */
        __assert_fail("mRearIdx >= mParseIdx","RecvBuffer.cpp",0x4c,
                      "int nsl::RecvBuffer::AvailableSize()");
      }
      if (this->mParseIdx < this->mRearIdx) {
        return (this->mParseIdx - this->mRearIdx) + iVar2;
      }
      if (this->mRearIdx == this->mParseIdx) {
        if (this->mFrontIdx == 0) {
          ClearUsedMsgs(this);
        }
        else {
          this->mRearIdx = 0;
          this->mParseIdx = 0;
        }
      }
    }
  }
  return 0;
}

// Address: 0x80ba458
// Name: nsl::RecvBuffer::Parse
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:141
// Evidence: ev_9e1caa052c1b377d41f71f6e512efde929a0f408af9e5c2fc21740b280fcb795
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: bool Parse(RecvBuffer * this, TCPUser * pUser) */

bool __thiscall nsl::RecvBuffer::Parse(RecvBuffer *this,TCPUser *pUser)

{
  undefined4 uVar1;
  undefined4 uVar2;
  bool bVar3;
  WorkThread *pWVar4;
  TraceLog *pTVar5;
  int iVar6;
  Message *local_30;
  undefined1 local_29;
  uint local_28;
  PACKET_HEADER *local_24;
  int local_20;
  
                    /* Unresolved local var: bool ret@[???] */
  local_29 = 1;
  bVar3 = TCPUser::isBindedSession(pUser);
  if (!bVar3) {
    pWVar4 = Threads::getLittleWorkThread(&pApp->super_Threads);
    pUser->pmWorkThread = pWVar4;
  }
  do {
    if (this->mRearIdx <= this->mParseIdx) {
LAB_080ba78a:
      ClearUsedMsgs(this);
      return (bool)local_29;
    }
                    /* Unresolved local var: int parsableLength@[???] */
    local_28 = this->mRearIdx - this->mParseIdx;
    if (local_28 < 0x12) {
      this->mParseStatus = 0;
      goto LAB_080ba78a;
    }
                    /* Unresolved local var: LPPACKET_HEADER pHeader@[???]
                       Unresolved local var: int msgSize@[???] */
    this->mParseStatus = 1;
    local_24 = (PACKET_HEADER *)(this->mQueue + this->mParseIdx);
    local_20 = PACKET_HEADER::getSize(local_24);
    if (local_20 < 0) {
      pTVar5 = G_TraceLog();
      TraceLog::sysLog(pTVar5,7,"ERR: msgsize < 0 ");
      return false;
    }
    iVar6 = TCPUser::GetMaxPacketSize(pUser);
    if ((iVar6 < local_20) || (this->mQueueSize + this->mMaxPacketSize < this->mParseIdx + local_20)
       ) {
      bVar3 = true;
    }
    else {
      bVar3 = false;
    }
    if (bVar3) {
      return false;
    }
    if ((int)local_28 < local_20) goto LAB_080ba78a;
                    /* Unresolved local var: Message * pMessage@[???] */
    local_30 = WorkThread::createOrderPool(pUser->pmWorkThread);
    if (local_30 == (Message *)0x0) {
      pTVar5 = G_TraceLog();
      TraceLog::sysLog(pTVar5,7,"FAIL: Message allocation");
      TCPUser::postDisconnected(pUser,3);
      goto LAB_080ba78a;
    }
    bVar3 = TCPUser::isActiveCloseSyncByWorker(pUser);
    uVar2 = Message::ident._4_4_;
    uVar1 = (undefined4)Message::ident;
    if (bVar3) {
      iVar6 = this->mParseIdx;
      pTVar5 = G_TraceLog();
      TraceLog::sysLog(pTVar5,7,"FAIL: Message From ActiveClose User - msg ident(%d) Qindex(%d)",
                       uVar1,uVar2,iVar6);
      if (local_30 != (Message *)0x0) {
        WorkThread::destroyOrderPool(pUser->pmWorkThread,local_30);
      }
      goto LAB_080ba78a;
    }
    Message::setUserToMessage(local_30,pUser);
    Message::setCellToMessage(local_30,this->mQueue + this->mParseIdx,local_20,local_20);
    Message::setUse(local_30,true);
    std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::push_back(&this->mRecvMsgs,&local_30)
    ;
    WorkThread::PushTransaction(pUser->pmWorkThread,&local_30->super_IMessageStruct);
    this->mParseIdx = this->mParseIdx + local_20;
    if (this->mParseIdx < 0) {
      pTVar5 = G_TraceLog();
      TraceLog::sysLog(pTVar5,7,"ERR: mParseIdx < 0 ");
      return false;
    }
    if (this->mPartialQueueSize <= this->mParseIdx) {
      if (this->mParseIdx != this->mRearIdx) {
        puts("wtf");
      }
      if (this->mParseIdx != this->mRearIdx) {
                    /* WARNING: Subroutine does not return */
        __assert_fail("mParseIdx == mRearIdx","RecvBuffer.cpp",0xf9,
                      "bool nsl::RecvBuffer::Parse(nsl::TCPUser*)");
      }
      if (this->mFrontIdx != 0) {
        this->mRearIdx = 0;
        this->mParseIdx = 0;
      }
    }
  } while( true );
}

// Address: 0x80ba7a2
// Name: nsl::RecvBuffer::ClearUsedMsgs
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:288
// Evidence: ev_21617e51db5a53dbea30351fe9c8265a24b1564c160bff63a4a9c5b2d843cafd
/* DWARF original prototype: bool ClearUsedMsgs(RecvBuffer * this) */

bool __thiscall nsl::RecvBuffer::ClearUsedMsgs(RecvBuffer *this)

{
  byte bVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  Message *this_00;
  int iVar5;
  undefined4 uVar6;
  undefined4 uVar7;
  bool bVar8;
  Message **ppMVar9;
  TCPUser *pTVar10;
  uchar *puVar11;
  byte *pbVar12;
  size_t sVar13;
  TraceLog *this_01;
  
                    /* Unresolved local var: Message * pRawMsg@[???]
                       Unresolved local var: int msgSize@[???] */
  while (bVar8 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::empty(&this->mRecvMsgs),
        !bVar8) {
    ppMVar9 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::front(&this->mRecvMsgs);
    this_00 = *ppMVar9;
    bVar8 = Message::getUse(this_00);
    if (bVar8) break;
                    /* Unresolved local var: TCPUser * pTcpUser@[???] */
    bVar8 = Message::getUse(this_00);
    if (bVar8) {
                    /* Unresolved local var: TCPUser * pTcpUserTmp@[???] */
      pTVar10 = Message::getUserFromMessage(this_00);
      puVar11 = TCPSocket::getPeerAdrs(pTVar10->pSock_);
      bVar1 = puVar11[3];
      puVar11 = TCPSocket::getPeerAdrs(pTVar10->pSock_);
      bVar2 = puVar11[2];
      puVar11 = TCPSocket::getPeerAdrs(pTVar10->pSock_);
      bVar3 = puVar11[1];
      pbVar12 = TCPSocket::getPeerAdrs(pTVar10->pSock_);
      uVar7 = Message::ident._4_4_;
      uVar6 = (undefined4)Message::ident;
      bVar4 = *pbVar12;
      sVar13 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::size(&this->mRecvMsgs);
      this_01 = G_TraceLog();
      TraceLog::sysLog(this_01,5,"force delete activeclose size(%d) ident(%d) ip(%d.%d.%d.%d)",
                       sVar13,uVar6,uVar7,(uint)bVar4,(uint)bVar3,(uint)bVar2,(uint)bVar1);
    }
    iVar5 = this_00->mSize;
    std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::pop_front(&this->mRecvMsgs);
    pTVar10 = Message::getUserFromMessage(this_00);
    WorkThread::destroyOrderPool(pTVar10->pmWorkThread,this_00);
    this->mFrontIdx = this->mFrontIdx + iVar5;
    if (this->mPartialQueueSize <= this->mFrontIdx) {
      this->mFrontIdx = 0;
    }
  }
  bVar8 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::empty(&this->mRecvMsgs);
  return bVar8;
}

// Address: 0x80ba968
// Name: nsl::RecvBuffer::GetFront
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:344
// Evidence: ev_f8e34e6ca984ae966b2f594ad04a1c82e177a72e8d5c3f6b053027cd0630c28d
/* DWARF original prototype: char * GetFront(RecvBuffer * this) */

char * __thiscall nsl::RecvBuffer::GetFront(RecvBuffer *this)

{
  return this->mQueue + this->mFrontIdx;
}

// Address: 0x80ba97c
// Name: nsl::RecvBuffer::AdjustRear
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:350
// Evidence: ev_c2fba41bf7b72f8e29a62aa60fb3558b4be979cb3197c3a7a877705cc51d2e86
/* DWARF original prototype: void AdjustRear(RecvBuffer * this, int size) */

void __thiscall nsl::RecvBuffer::AdjustRear(RecvBuffer *this,int size)

{
  if (0 < size) {
    this->mRearIdx = this->mRearIdx + size;
  }
  return;
}

// Address: 0x80ba998
// Name: nsl::RecvBuffer::GetRear
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:359
// Evidence: ev_98d443e831da403455b7362e4501e6e77a5a7dc6a8b5859bb19aae2e4eda3e3f
/* DWARF original prototype: char * GetRear(RecvBuffer * this) */

char * __thiscall nsl::RecvBuffer::GetRear(RecvBuffer *this)

{
  return this->mQueue + this->mRearIdx;
}

// Address: 0x80ba9ab
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:370
// Evidence: ev_0fdcbcbdccb56e52b4799c5410246a4064b80844370117e41c8ae686fd1b4e74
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

// Address: 0x80baa6d
// Name: _GLOBAL__I__ZN3nsl10RecvBufferC2Eii
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/RecvBuffer.cpp:370
// Evidence: ev_d38591c9bcf1b3f24983c1382a82bf3d178770ae0190c4f88bcc47e372056834
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl10RecvBufferC2Eii(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

