/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80adef0
// Name: nsl::TCPSendThread::TCPSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:21
// Evidence: ev_466a1f154a662353bd4be054d1941eb11372b396d03f68ced35f8399792143c5
/* DWARF original prototype: void TCPSendThread(TCPSendThread * this) */

void __thiscall nsl::TCPSendThread::TCPSendThread(TCPSendThread *this)

{
  deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_> *__c;
  deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_> local_34;
  
  Thread::Thread(&this->super_Thread);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__TCPSendThread_08160a70;
                    /* try { // try from 080adf12 to 080adf16 has its CatchHandler @ 080adf9b */
  std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>::deque(&local_34);
  __c = &local_34;
                    /* try { // try from 080adf27 to 080adf2b has its CatchHandler @ 080adf2e */
  std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::queue
            (&this->sendQueue,__c);
                    /* try { // try from 080adf49 to 080adf4d has its CatchHandler @ 080adf9b */
  std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>::~deque(&local_34,(int)__c);
  this->mQueueSize = 0;
  this->sequence = 0;
  pthread_mutex_init((pthread_mutex_t *)&this->senderLock,(pthread_mutexattr_t *)0x0);
  pthread_cond_init((pthread_cond_t *)&this->isEmpty,(pthread_condattr_t *)0x0);
  return;
}

// Address: 0x80adfb6
// Name: nsl::TCPSendThread::PushSendMsg
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:41
// Evidence: ev_a814751d87dcb776d0aa0ade3aa8da37b7dfcf1ec016c53336cea72973293519
/* DWARF original prototype: void PushSendMsg(TCPSendThread * this, Message * msg) */

void __thiscall nsl::TCPSendThread::PushSendMsg(TCPSendThread *this,Message *msg)

{
  undefined4 uVar1;
  undefined4 uVar2;
  bool bVar3;
  TraceLog *pTVar4;
  TCPUser *local_10;
  
                    /* Unresolved local var: TCPUser * u@[???] */
  pTVar4 = G_TraceLog();
  TraceLog::sysLog(pTVar4,8,"In PushSendUser");
  pthread_mutex_lock((pthread_mutex_t *)&this->senderLock);
  local_10 = Message::getUserFromMessage(msg);
  bVar3 = TCPUser::isAboutToDisconnect(local_10);
  if (!bVar3) {
    bVar3 = TCPUser::isDisconnected(local_10);
    if (!bVar3) {
      bVar3 = false;
      goto LAB_080ae021;
    }
  }
  bVar3 = true;
LAB_080ae021:
  if (bVar3) {
    TCPUser::SetSending(local_10,false);
    Message::initialize(msg);
    SendDataPoolFree(this,msg,local_10);
    uVar2 = Message::ident._4_4_;
    uVar1 = (undefined4)Message::ident;
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,8,"SEND FREE msg=%d",uVar1,uVar2);
    pthread_cond_signal((pthread_cond_t *)&this->isEmpty);
    pthread_mutex_unlock((pthread_mutex_t *)&this->senderLock);
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,8,"66don\'t put this user");
  }
  else {
    TCPUser::IncPendingSendNum(local_10);
    TCPUser::SetSending(local_10,true);
    bVar3 = Message::GetWouldBlock(msg);
    if (bVar3) {
      TCPUser::PushWouldBlockMessage(local_10,msg);
    }
    else {
      TCPUser::PushSendMessage(local_10,msg);
    }
    std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::push
              (&this->sendQueue,&local_10);
    this->mQueueSize = this->mQueueSize + 1;
    pthread_cond_signal((pthread_cond_t *)&this->isEmpty);
    pthread_mutex_unlock((pthread_mutex_t *)&this->senderLock);
    pTVar4 = G_TraceLog();
    TraceLog::sysLog(pTVar4,8,"out PushSendUser");
  }
  return;
}

// Address: 0x80ae18c
// Name: nsl::TCPSendThread::PopSendMsg
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:145
// Evidence: ev_9f84e84ed099fb21494b977cdc4d6fe69b8e43441a2b5bc5947677d86c584de8
/* DWARF original prototype: Message * PopSendMsg(TCPSendThread * this) */

Message * __thiscall nsl::TCPSendThread::PopSendMsg(TCPSendThread *this)

{
  TraceLog *pTVar1;
  size_t sVar2;
  TCPUser **ppTVar3;
  Message *this_00;
  TCPUser *this_01;
  
                    /* Unresolved local var: TCPUser * pTcpUser@[???]
                       Unresolved local var: Message * msg@[???] */
  pTVar1 = G_TraceLog();
  TraceLog::sysLog(pTVar1,8,"In PopSendUser this=%x",this);
  pthread_mutex_lock((pthread_mutex_t *)&this->senderLock);
  while( true ) {
    sVar2 = std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::
            size(&this->sendQueue);
    if (sVar2 != 0) break;
    pthread_cond_wait((pthread_cond_t *)&this->isEmpty,(pthread_mutex_t *)&this->senderLock);
  }
  ppTVar3 = std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::
            front(&this->sendQueue);
  this_00 = TCPUser::PopSendMessage(*ppTVar3);
  std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::pop
            (&this->sendQueue);
  this->mQueueSize = this->mQueueSize - 1;
  this_01 = Message::getUserFromMessage(this_00);
  TCPUser::DecPendingSendNum(this_01);
  pthread_mutex_unlock((pthread_mutex_t *)&this->senderLock);
  pTVar1 = G_TraceLog();
  TraceLog::sysLog(pTVar1,8,"Out PopSendUser");
  return this_00;
}

// Address: 0x80ae27c
// Name: nsl::TCPSendThread::SendDataPoolFree
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:205
// Evidence: ev_8289de08749c423f9ce10ce955a442ad79b59bf36ee14b2be8c944e847888b82
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void SendDataPoolFree(TCPSendThread * this, Message * msg, TCPUser *
   pUser) */

void __thiscall
nsl::TCPSendThread::SendDataPoolFree(TCPSendThread *this,Message *msg,TCPUser *pUser)

{
  undefined4 uVar1;
  undefined4 uVar2;
  TraceLog *this_00;
  CommonDataPool *this_01;
  
  TCPUser::SetSending(pUser,false);
  Message::initialize(msg);
  uVar2 = Message::ident._4_4_;
  uVar1 = (undefined4)Message::ident;
  this_00 = G_TraceLog();
  TraceLog::sysLog(this_00,8,&DAT_081608d4,uVar1,uVar2);
  this_01 = DataPools::getCommonDataPool(&pApp->super_DataPools,msg->mOwnerWorkId);
  CommonDataPool::destroySendMessage(this_01,msg);
  return;
}

// Address: 0x80ae304
// Name: nsl::TCPSendThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:216
// Evidence: ev_80e659a21c85c45a508e0a037b1a0390def7d8395e0fa8b3e00301dc146c9996
/* DWARF original prototype: void loop(TCPSendThread * this, void * temp) */

void __thiscall nsl::TCPSendThread::loop(TCPSendThread *this,void *temp)

{
  bool bVar1;
  TraceLog *pTVar2;
  Message *this_00;
  TCPUser *this_01;
  CMsgCell *this_02;
  LPPACKET_HEADER pPVar3;
  CMsgCell *pCVar4;
  DWORD DVar5;
  int iVar6;
  uint uVar7;
  TMsgCell<524288> TStack_80044;
  
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???]
                       Unresolved local var: CMsgCell * encMsg@[???]
                       Unresolved local var: MSGCELL512K tmpbuffer@[???]
                       Unresolved local var: CMsgCell * zipMsg@[???]
                       Unresolved local var: TCPUser * pUser@[???]
                       Unresolved local var: int CompressLen@[???] */
  printf("Start up TCPSendThread-%p\n",temp);
  pTVar2 = G_TraceLog();
  TraceLog::sysLog(pTVar2,8,"Start up TCPSendThread");
  TMsgCell<524288>::TMsgCell(&TStack_80044);
LAB_080ae34d:
  do {
                    /* try { // try from 080ae353 to 080ae5da has its CatchHandler @ 080ae5e0 */
    this_00 = PopSendMsg(this);
    this_01 = Message::getUserFromMessage(this_00);
    bVar1 = TCPUser::isAboutToDisconnect(this_01);
    if (bVar1) {
LAB_080ae387:
      bVar1 = true;
    }
    else {
      bVar1 = TCPUser::isDisconnected(this_01);
      if (bVar1) goto LAB_080ae387;
      bVar1 = false;
    }
    if (bVar1) {
      SendDataPoolFree(this,this_00,this_01);
      goto LAB_080ae34d;
    }
    this_02 = Message::getCellFromMessage(this_00);
    pPVar3 = CMsgCell::GetPacket(this_02);
    uVar7 = this->sequence;
    pPVar3->sequence = uVar7;
    this->sequence = uVar7 + 1;
    uVar7 = this_01->mUserId;
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,8,"SEND MSG who id=%d, add=%p",uVar7,this_01);
    pCVar4 = Message::getCellFromMessage(this_00);
    pPVar3 = CMsgCell::GetPacket(pCVar4);
    DVar5 = PACKET_HEADER::getCategory(pPVar3);
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,8,"SEND PCK ct    =%d",DVar5);
    pCVar4 = Message::getCellFromMessage(this_00);
    pPVar3 = CMsgCell::GetPacket(pCVar4);
    DVar5 = PACKET_HEADER::getPacketID(pPVar3);
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,8,"SEND PCK id    =%d",DVar5);
    pCVar4 = Message::getCellFromMessage(this_00);
    pPVar3 = CMsgCell::GetPacket(pCVar4);
    uVar7 = pPVar3->sLength;
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,8,"SEND PCK size  =%d",uVar7);
    iVar6 = Message::getDataTypeMask(this_00,2);
    if (iVar6 == 0) {
      pTVar2 = G_TraceLog();
      TraceLog::sysLog(pTVar2,8,&DAT_0816097b,uVar7);
      iVar6 = TCPUser::onWriteByCMsg(this_01,this_02);
      if (iVar6 == 0) {
        Message::setOffDataTypeMask(this_00,0);
        Message::setOnDataTypeMask(this_00,0);
        iVar6 = CMsgCell::GetSize(this_02);
        pTVar2 = G_TraceLog();
        TraceLog::sysLog(pTVar2,8,&DAT_08160984,iVar6);
        Message::SetWouldBlock(this_00);
        PushSendMsg(this,this_00);
        goto LAB_080ae34d;
      }
      uVar7 = TCPUser::GetPendingSendNum(this_01);
      if (uVar7 == 0) {
        TCPUser::SetSending(this_01,false);
      }
    }
    SendDataPoolFree(this,this_00,this_01);
  } while( true );
}

// Address: 0x80ae5fe
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:428
// Evidence: ev_f1fbe56d1d30824af76e3b3b3292e9b86925bffd139431685118ef2f09d71313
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

// Address: 0x80ae6c0
// Name: _GLOBAL__I__ZN3nsl13TCPSendThreadC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TCPSendThread.cpp:428
// Evidence: ev_a164d3818d9ea9b22490606e674dc625aa6dde14071426f1f55572031ffc5960
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl13TCPSendThreadC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

