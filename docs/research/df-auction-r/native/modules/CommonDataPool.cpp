/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x809feb0
// Name: nsl::CommonDataPool::CommonDataPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:10
// Evidence: ev_545cdd403faeded349cf295df2d59be0979be2f13f635129262823a06f3159c7
/* DWARF original prototype: void CommonDataPool(CommonDataPool * this) */

void __thiscall nsl::CommonDataPool::CommonDataPool(CommonDataPool *this)

{
  object_pool_by_boost_pool<nsl::Message,_int,_int,_int> *poVar1;
  object_pool_by_boost_pool<nsl::SendBuffer,_int,_int,_int> *this_00;
  object_pool_by_boost_pool<nsl::DbBuffer,_int,_int,_int> *this_01;
  
  this->_vptr_CommonDataPool = (_func_int_varargs **)&PTR___cxa_pure_virtual_0815ea90;
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->mSendPoolLock);
                    /* try { // try from 0809fed9 to 0809fedd has its CatchHandler @ 080a0008 */
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->mMsgPoolLock);
                    /* try { // try from 0809fee5 to 0809fee9 has its CatchHandler @ 0809fff0 */
  poVar1 = operator_new(0x20);
                    /* try { // try from 0809fef9 to 0809fefd has its CatchHandler @ 0809ff00 */
  object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::object_pool_by_boost_pool(poVar1,0x20);
  this->mSendMessagePool = poVar1;
                    /* try { // try from 0809ff24 to 0809ff28 has its CatchHandler @ 0809fff0 */
  this_00 = operator_new(0x20);
                    /* try { // try from 0809ff38 to 0809ff3c has its CatchHandler @ 0809ff3f */
  object_pool_by_boost_pool<nsl::SendBuffer,_int,_int,_int>::object_pool_by_boost_pool(this_00,0x20)
  ;
  this->mBufferSend = this_00;
                    /* try { // try from 0809ff63 to 0809ff67 has its CatchHandler @ 0809fff0 */
  poVar1 = operator_new(0x20);
                    /* try { // try from 0809ff77 to 0809ff7b has its CatchHandler @ 0809ff7e */
  object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::object_pool_by_boost_pool(poVar1,0x20);
  this->mMessagePool = poVar1;
                    /* try { // try from 0809ff9f to 0809ffa3 has its CatchHandler @ 0809fff0 */
  this_01 = operator_new(0x20);
                    /* try { // try from 0809ffb3 to 0809ffb7 has its CatchHandler @ 0809ffba */
  object_pool_by_boost_pool<nsl::DbBuffer,_int,_int,_int>::object_pool_by_boost_pool(this_01,0x20);
  this->mBufPool = this_01;
  this->pool_send_msg = 0;
  this->pool_send_buf = 0;
  return;
}

// Address: 0x80a0026
// Name: nsl::CommonDataPool::~CommonDataPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:24
// Evidence: ev_9992a7b76fb5494dc6104d71577134852dd9ef008dccb8307d8ae94c898acf3f
/* WARNING: Removing unreachable block (ram,0x080a007c) */
/* DWARF original prototype: void ~CommonDataPool(CommonDataPool * this, int __in_chrg) */

void __thiscall nsl::CommonDataPool::~CommonDataPool(CommonDataPool *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_CommonDataPool = (_func_int_varargs **)&PTR___cxa_pure_virtual_0815ea90;
                    /* try { // try from 080a0040 to 080a0044 has its CatchHandler @ 080a0047 */
  TThreadLock<nsl::ThreadLock_linux>::~TThreadLock(&this->mMsgPoolLock,in_stack_ffffffe8);
  TThreadLock<nsl::ThreadLock_linux>::~TThreadLock(&this->mSendPoolLock,in_stack_ffffffe8);
  return;
}

// Address: 0x80a008e
// Name: nsl::CommonDataPool::~CommonDataPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:24
// Evidence: ev_23b3d3b2a9930227b0e2a7c7c6fbbf79b2f201dbd25408c72c00f7f2b78fe7d2
/* DWARF original prototype: void ~CommonDataPool(CommonDataPool * this, int __in_chrg) */

void __thiscall nsl::CommonDataPool::~CommonDataPool(CommonDataPool *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~CommonDataPool(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80a00ac
// Name: nsl::CommonDataPool::getSendMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:30
// Evidence: ev_fd977a22cf54b225155b369579b4bd5ae006e9de8d5ff6796511fe7bc52d2b12
/* DWARF original prototype: Message * getSendMessage(CommonDataPool * this, TCPUser * u) */

Message * __thiscall nsl::CommonDataPool::getSendMessage(CommonDataPool *this,TCPUser *u)

{
  Message *pMVar1;
  ENUM_DATA_TYPE bit;
  int in_GS_OFFSET;
  SendBuffer *__in_chrg;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_18;
  Message *local_14;
  SendBuffer *local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: SendBuffer * pSendBuffer@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_18,&this->mSendPoolLock)
  ;
                    /* try { // try from 080a00d2 to 080a0169 has its CatchHandler @ 080a01db */
  local_14 = object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::construct
                       (this->mSendMessagePool);
  if (local_14 == (Message *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("msg && \"mSendMessagePool\"","CommonDataPool.cpp",0x22,
                  "nsl::Message* nsl::CommonDataPool::getSendMessage(nsl::TCPUser*)");
  }
  Message::setWorkId(local_14,*(uint *)(in_GS_OFFSET + -4));
  Message::setUserToMessage(local_14,u);
  bit = TCPUser::getSendDataType(u);
  Message::setOnDataTypeMask(local_14,bit);
  local_10 = object_pool_by_boost_pool<nsl::SendBuffer,_int,_int,_int>::malloc(this->mBufferSend);
  if (local_10 == (SendBuffer *)0x0) {
    puts("wtf");
  }
  if (local_10 == (SendBuffer *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("pSendBuffer && \"getSendMessage\"","CommonDataPool.cpp",0x2e,
                  "nsl::Message* nsl::CommonDataPool::getSendMessage(nsl::TCPUser*)");
  }
  __in_chrg = local_10;
  Message::setStringToMessage(local_14,local_10);
  pMVar1 = local_14;
  this->pool_send_msg = this->pool_send_msg + 1;
  this->pool_send_buf = this->pool_send_buf + 1;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_18,(int)__in_chrg);
  return pMVar1;
}

// Address: 0x80a01f6
// Name: nsl::CommonDataPool::destroySendMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:57
// Evidence: ev_c82cece808541caa68b134f62423953e907cd7cbf295244e20487de53224c4ec
/* DWARF original prototype: void destroySendMessage(CommonDataPool * this, Message * msg) */

void __thiscall nsl::CommonDataPool::destroySendMessage(CommonDataPool *this,Message *msg)

{
  SendBuffer *p;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_10,&this->mSendPoolLock)
  ;
  p = Message::getSendBufferFromMessage(msg);
                    /* try { // try from 080a022b to 080a0244 has its CatchHandler @ 080a0275 */
  object_pool_by_boost_pool<nsl::SendBuffer,_int,_int,_int>::free(this->mBufferSend,p);
  object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::free(this->mSendMessagePool,msg);
  this->pool_send_msg = this->pool_send_msg + -1;
  this->pool_send_buf = this->pool_send_buf + -1;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_10,(int)msg);
  return;
}

// Address: 0x80a0290
// Name: nsl::CommonDataPool::createMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:69
// Evidence: ev_7080b6ea0d669e1c0f5ec503a024f9693af060746a7e39678cc4ac2cbca6d369
/* DWARF original prototype: Message * createMessage(CommonDataPool * this, int msgType) */

Message * __thiscall nsl::CommonDataPool::createMessage(CommonDataPool *this,int msgType)

{
  Message *pMVar1;
  DbBuffer *pBuffer;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_18;
  Message *local_14;
  DbBuffer *local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: Message * r@[???]
                       Unresolved local var: DbBuffer * pBuf@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_18,&this->mMsgPoolLock);
                    /* try { // try from 080a02b6 to 080a02d6 has its CatchHandler @ 080a032d */
  local_14 = object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::construct(this->mMessagePool);
  (local_14->super_IMessageStruct).mMsgType = (char)msgType;
  pBuffer = object_pool_by_boost_pool<nsl::DbBuffer,_int,_int,_int>::malloc(this->mBufPool);
  local_10 = pBuffer;
  if (pBuffer == (DbBuffer *)0x0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("pBuf && \"mBufPool\"","CommonDataPool.cpp",0x4b,
                  "nsl::Message* nsl::CommonDataPool::createMessage(int)");
  }
  Message::setStringToMessage(local_14,pBuffer);
  pMVar1 = local_14;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_18,(int)pBuffer);
  return pMVar1;
}

// Address: 0x80a0348
// Name: nsl::CommonDataPool::destroyMessage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:82
// Evidence: ev_9f20150d69fb3da5a7034d8693d902fc3f19c0c7a13e4a36098280fcfcf510ae
/* DWARF original prototype: void destroyMessage(CommonDataPool * this, Message * pMessage) */

void __thiscall nsl::CommonDataPool::destroyMessage(CommonDataPool *this,Message *pMessage)

{
  DbBuffer *p;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_10,&this->mMsgPoolLock);
  p = Message::getDbBufferFromMessage(pMessage);
                    /* try { // try from 080a037d to 080a0396 has its CatchHandler @ 080a0399 */
  object_pool_by_boost_pool<nsl::DbBuffer,_int,_int,_int>::free(this->mBufPool,p);
  object_pool_by_boost_pool<nsl::Message,_int,_int,_int>::free(this->mMessagePool,pMessage);
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_10,(int)pMessage);
  return;
}

// Address: 0x80a03c6
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:90
// Evidence: ev_721a964f76bb5a49cc20e154aad39e736c875f200c7711c276342a4e6cf25e61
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
  }
  return;
}

// Address: 0x80a0443
// Name: _GLOBAL__I__ZN3nsl14CommonDataPoolC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/CommonDataPool.cpp:90
// Evidence: ev_da17c59e8b88a2087bd6f82ba1bf72ccdd751484a0031a082bc32d9714824c29
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl14CommonDataPoolC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

