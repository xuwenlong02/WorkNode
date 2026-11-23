/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a0af8
// Name: nsl::DataPool::DataPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:29
// Evidence: ev_546636aee5fba562bb2022505a63de76a12ac7e3de1ea70fac659bcc9f4e64ee
/* DWARF original prototype: void DataPool(DataPool * this) */

void __thiscall nsl::DataPool::DataPool(DataPool *this)

{
  object_pool<nsl::Message,_boost::default_user_allocator_new_delete> *this_00;
  object_pool<nsl::SendBuffer,_boost::default_user_allocator_new_delete> *this_01;
  object_pool_by_boost_pool<nsl::TCPSocket,_int,_int,_int> *this_02;
  object_pool_by_boost_pool<nsl::TCPUser,_int,_int,_int> *this_03;
  
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->LogSendMsgLock);
                    /* try { // try from 080a0b16 to 080a0b1a has its CatchHandler @ 080a0c26 */
  this_00 = operator_new(0x1c);
                    /* try { // try from 080a0b32 to 080a0b36 has its CatchHandler @ 080a0b39 */
  boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::object_pool
            (this_00,0x400,0);
  this->LogSendMessagePool = this_00;
                    /* try { // try from 080a0b5d to 080a0b61 has its CatchHandler @ 080a0c26 */
  this_01 = operator_new(0x1c);
                    /* try { // try from 080a0b79 to 080a0b7d has its CatchHandler @ 080a0b80 */
  boost::object_pool<nsl::SendBuffer,_boost::default_user_allocator_new_delete>::object_pool
            (this_01,0x400,0);
  this->BufferLogSend = this_01;
                    /* try { // try from 080a0ba4 to 080a0ba8 has its CatchHandler @ 080a0c26 */
  this_02 = operator_new(0x20);
                    /* try { // try from 080a0bb8 to 080a0bbc has its CatchHandler @ 080a0bbf */
  object_pool_by_boost_pool<nsl::TCPSocket,_int,_int,_int>::object_pool_by_boost_pool(this_02,0x800)
  ;
  this->TCPSocketPool = this_02;
                    /* try { // try from 080a0bdf to 080a0be3 has its CatchHandler @ 080a0c26 */
  this_03 = operator_new(0x20);
                    /* try { // try from 080a0bf3 to 080a0bf7 has its CatchHandler @ 080a0bfa */
  object_pool_by_boost_pool<nsl::TCPUser,_int,_int,_int>::object_pool_by_boost_pool(this_03,0x800);
  this->TCPUserPool = this_03;
  this->mTcpUserCount = 0;
  return;
}

// Address: 0x80a0c44
// Name: nsl::DataPool::getLogMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:44
// Evidence: ev_f0387ea2e455921cf96b88d4b5ca38fd0f7a6eeada5f0ee974e9b6ec57dea778
/* DWARF original prototype: Message * getLogMessage(DataPool * this, TCPUser * u) */

Message * __thiscall nsl::DataPool::getLogMessage(DataPool *this,TCPUser *u)

{
  Message *pMVar1;
  ENUM_DATA_TYPE bit;
  SendBuffer *pSendBuffer;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_18;
  Message *local_14;
  SendBuffer *local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: SendBuffer * pSendBuffer@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
            (&local_18,&this->LogSendMsgLock);
                    /* try { // try from 080a0c6a to 080a0cab has its CatchHandler @ 080a0cd8 */
  local_14 = boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::malloc
                       (this->LogSendMessagePool);
  Message::setUserToMessage(local_14,u);
  bit = TCPUser::getSendDataType(u);
  Message::setOnDataTypeMask(local_14,bit);
  pSendBuffer = boost::object_pool<nsl::SendBuffer,_boost::default_user_allocator_new_delete>::
                malloc(this->BufferLogSend);
  local_10 = pSendBuffer;
  Message::setStringToMessage(local_14,pSendBuffer);
  pMVar1 = local_14;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_18,(int)pSendBuffer);
  return pMVar1;
}

// Address: 0x80a0cf4
// Name: nsl::DataPool::destroyLogMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:59
// Evidence: ev_f7a8dc6b60898076f1927293bf587bd4ee9a4f40cc74b6a418576b0125d2a07f
/* DWARF original prototype: void destroyLogMessage(DataPool * this, Message * msg) */

void __thiscall nsl::DataPool::destroyLogMessage(DataPool *this,Message *msg)

{
  SendBuffer *chunk;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
            (&local_10,&this->LogSendMsgLock);
  chunk = Message::getSendBufferFromMessage(msg);
                    /* try { // try from 080a0d29 to 080a0d42 has its CatchHandler @ 080a0d45 */
  boost::object_pool<nsl::SendBuffer,_boost::default_user_allocator_new_delete>::free
            (this->BufferLogSend,chunk);
  boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::free
            (this->LogSendMessagePool,msg);
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_10,(int)msg);
  return;
}

// Address: 0x80a0d72
// Name: nsl::DataPool::createTCPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:68
// Evidence: ev_3ae2e22858c8bbd8ea328cd51d867e1c858e261e7411b6fced042e0b1fdeb286
/* DWARF original prototype: TCPSocket * createTCPSocket(DataPool * this) */

TCPSocket * __thiscall nsl::DataPool::createTCPSocket(DataPool *this)

{
  TCPSocket *pTVar1;
  
                    /* Unresolved local var: TCPSocket * r@[???] */
  pTVar1 = object_pool_by_boost_pool<nsl::TCPSocket,_int,_int,_int>::construct(this->TCPSocketPool);
  if (pTVar1 == (TCPSocket *)0x0) {
    pTVar1 = (TCPSocket *)0x0;
  }
  return pTVar1;
}

// Address: 0x80a0d9a
// Name: nsl::DataPool::destroyTCPSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:81
// Evidence: ev_170f4a7a01a95b60cb5888249db21699d659c00e95bf62e20a0a269ab89a31bd
/* DWARF original prototype: void destroyTCPSocket(DataPool * this, TCPSocket * pTCPSocket) */

void __thiscall nsl::DataPool::destroyTCPSocket(DataPool *this,TCPSocket *pTCPSocket)

{
  object_pool_by_boost_pool<nsl::TCPSocket,_int,_int,_int>::free(this->TCPSocketPool,pTCPSocket);
  return;
}

// Address: 0x80a0db6
// Name: nsl::DataPool::createTCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:87
// Evidence: ev_53d5a47f3c82caabda089d176d17caf41d5968005ee7405542e596274ffe41fb
/* DWARF original prototype: TCPUser * createTCPUser(DataPool * this) */

TCPUser * __thiscall nsl::DataPool::createTCPUser(DataPool *this)

{
  TCPUser *this_00;
  uint uVar1;
  TraceLog *this_01;
  
                    /* Unresolved local var: TCPUser * r@[???] */
  this_00 = object_pool_by_boost_pool<nsl::TCPUser,_int,_int,_int>::construct(this->TCPUserPool);
  if (this_00 == (TCPUser *)0x0) {
    this_00 = (TCPUser *)0x0;
  }
  else {
    TCPUser::initialize(this_00);
    this->mTcpUserCount = this->mTcpUserCount + 1;
    uVar1 = GetTcpUserCount(this);
    this_01 = G_TraceLog();
    TraceLog::sysLog(this_01,3,"createTCPUser(): Total Con = %d",uVar1);
  }
  return this_00;
}

// Address: 0x80a0e2c
// Name: nsl::DataPool::destroyTCPUser
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:105
// Evidence: ev_93d96271dd186748493a54ab718dcf73651d72dfa10108ec719bc72d001f12db
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void destroyTCPUser(DataPool * this, TCPUser * pTCPUser) */

void __thiscall nsl::DataPool::destroyTCPUser(DataPool *this,TCPUser *pTCPUser)

{
  bool bVar1;
  WorkThread *pWVar2;
  size_t sVar3;
  uint uVar4;
  uint uVar5;
  TraceLog *pTVar6;
  ISession *pIVar7;
  TCPSocket *this_00;
  TCPReactor *this_01;
  int __in_chrg;
  
                    /* Unresolved local var: TCPSocket * s@[???] */
  bVar1 = TCPUser::isBindedSession(pTCPUser);
  if (bVar1) {
    pWVar2 = TCPUser::getWorkThread(pTCPUser);
    sVar3 = std::
            queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
            ::size(&pWVar2->orderQueue);
    uVar4 = TCPUser::GetPendingSendNum(pTCPUser);
    uVar5 = TCPUser::GetPendingWorkNum(pTCPUser);
    bVar1 = TCPUser::IsSending(pTCPUser);
    pTVar6 = G_TraceLog();
    TraceLog::sysLog(pTVar6,8,"destroy!!! isSending=%d, rp-%d, sp-%d, wc-%d",(uint)bVar1,uVar5,uVar4
                     ,sVar3);
  }
  else {
    uVar4 = TCPUser::GetPendingSendNum(pTCPUser);
    uVar5 = TCPUser::GetPendingWorkNum(pTCPUser);
    bVar1 = TCPUser::IsSending(pTCPUser);
    pTVar6 = G_TraceLog();
    TraceLog::sysLog(pTVar6,8,"destroy!!! isSending=%d, rp-%d, sp-%d",(uint)bVar1,uVar5,uVar4);
  }
  bVar1 = TCPUser::IsSending(pTCPUser);
  if (bVar1) {
                    /* Unresolved local var: __int64 curTime@[???] */
    uVar4 = time((time_t *)0x0);
    if ((int)pTCPUser->DisLast_ == 0 && *(int *)((int)&pTCPUser->DisLast_ + 4) == 0) {
      *(uint *)&pTCPUser->DisLast_ = uVar4;
      *(int *)((int)&pTCPUser->DisLast_ + 4) = (int)uVar4 >> 0x1f;
      pTCPUser->bDisconnected_ = false;
      return;
    }
    uVar5 = (uint)pTCPUser->DisLast_;
    if ((((int)uVar4 >> 0x1f) - *(int *)((int)&pTCPUser->DisLast_ + 4) == (uint)(uVar4 < uVar5)) &&
       (uVar4 - uVar5 < 0x78)) {
      pTCPUser->bDisconnected_ = false;
      return;
    }
  }
  pTVar6 = G_TraceLog();
  TraceLog::sysLog(pTVar6,8,"destroy!!!aaa");
  TCPUser::ClearRecvMsgs(pTCPUser);
  pTVar6 = G_TraceLog();
  TraceLog::sysLog(pTVar6,8,"destroy!!!bbb");
  pIVar7 = TCPUser::getSession(pTCPUser);
  if (pIVar7 != (ISession *)0x0) {
    pIVar7 = TCPUser::getSession(pTCPUser);
    (**pIVar7->_vptr_ISession)(pIVar7,0);
    TCPUser::setSession(pTCPUser,(ISession *)0x0);
  }
  this_00 = TCPUser::getSocket(pTCPUser);
  if (this_00 != (TCPSocket *)0x0) {
                    /* Unresolved local var: TCPReactor * r@[???] */
    this_01 = Reactor::getReactor(&pApp->super_Reactor);
    EpollReactor<nsl::TCPUser>::unregistHandle(this_01,pTCPUser);
    TCPSocket::close(this_00);
    destroyTCPSocket(this,this_00);
  }
  TCPUser::setSocket(pTCPUser,(TCPSocket *)0x0);
  __in_chrg = 0;
  TCPUser::SetSending(pTCPUser,false);
  pTCPUser->bDisconnected_ = true;
  TCPUser::~TCPUser(pTCPUser,__in_chrg);
  object_pool_by_boost_pool<nsl::TCPUser,_int,_int,_int>::free(this->TCPUserPool,pTCPUser);
  this->mTcpUserCount = this->mTcpUserCount - 1;
  uVar4 = GetTcpUserCount(this);
  pTVar6 = G_TraceLog();
  TraceLog::sysLog(pTVar6,3,"destroyTCPUser(): Total Con = %d",uVar4);
  return;
}

// Address: 0x80a10f8
// Name: nsl::DataPool::GetTcpUserCount
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:231
// Evidence: ev_bb8179484910da5ba42d642ba367ad6ab7bbc05f1e5a771c02a92410a0ccc0f3
/* DWARF original prototype: uint GetTcpUserCount(DataPool * this) */

uint __thiscall nsl::DataPool::GetTcpUserCount(DataPool *this)

{
  return this->mTcpUserCount;
}

// Address: 0x80a1103
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:236
// Evidence: ev_276520eada92a012d9184500c64e147ee20fe1c1c4b3037f632eb7530f2f633f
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

// Address: 0x80a11c5
// Name: _GLOBAL__I__ZN3nsl7Message5identE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/DataPool.cpp:236
// Evidence: ev_b2ef11f5063e58ee61dea9dadd661c61cf7541a5652147a9c5222acf1520cae2
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl7Message5identE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

