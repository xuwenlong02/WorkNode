/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a5898
// Name: nsl::NSLDBThread::NSLDBThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:16
// Evidence: ev_ea9a32ca6fe42ecfc0e1e69b113a1bbdaa4fe568de593be6d203944930abf27a
/* DWARF original prototype: void NSLDBThread(NSLDBThread * this) */

void __thiscall nsl::NSLDBThread::NSLDBThread(NSLDBThread *this)

{
  deque<nsl::Message*,_std::allocator<nsl::Message*>_> *__c;
  deque<nsl::Message*,_std::allocator<nsl::Message*>_> local_34;
  
  Thread::Thread(&this->super_Thread);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__NSLDBThread_0815fc78;
                    /* try { // try from 080a58ba to 080a58be has its CatchHandler @ 080a5955 */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::deque(&local_34);
  __c = &local_34;
                    /* try { // try from 080a58cf to 080a58d3 has its CatchHandler @ 080a58d6 */
  std::queue<nsl::Message*,_std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>_>::queue
            (&this->dbQueue,__c);
                    /* try { // try from 080a58f1 to 080a58f5 has its CatchHandler @ 080a5955 */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::~deque(&local_34,(int)__c);
  this->mQueueSize = 0;
  this->mTransactionCntPerSec = 0;
  pthread_mutex_init((pthread_mutex_t *)&this->dbLock,(pthread_mutexattr_t *)0x0);
  pthread_cond_init((pthread_cond_t *)&this->isFull,(pthread_condattr_t *)0x0);
  pthread_cond_init((pthread_cond_t *)&this->isEmpty,(pthread_condattr_t *)0x0);
  return;
}

// Address: 0x80a5970
// Name: nsl::NSLDBThread::PushTransaction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:37
// Evidence: ev_cb9bd9338d2e25168fc6528ad618844c0530e2e867eb798334410616db2ae813
/* DWARF original prototype: void PushTransaction(NSLDBThread * this, Message * pMessage) */

void __thiscall nsl::NSLDBThread::PushTransaction(NSLDBThread *this,Message *pMessage)

{
  pthread_mutex_lock((pthread_mutex_t *)&this->dbLock);
  this->mQueueSize = this->mQueueSize + 1;
  std::queue<nsl::Message*,_std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>_>::push
            (&this->dbQueue,&pMessage);
  pthread_cond_signal((pthread_cond_t *)&this->isEmpty);
  pthread_mutex_unlock((pthread_mutex_t *)&this->dbLock);
  return;
}

// Address: 0x80a59c8
// Name: nsl::NSLDBThread::PopTransaction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:77
// Evidence: ev_8f034e11e687cecc06d566551a5f4e253dda5f46ff794637ec7d79afadd75c0c
/* DWARF original prototype: Message * PopTransaction(NSLDBThread * this) */

Message * __thiscall nsl::NSLDBThread::PopTransaction(NSLDBThread *this)

{
  Message *pMVar1;
  size_t sVar2;
  Message **ppMVar3;
  
                    /* Unresolved local var: Message * pMsg@[???] */
  pthread_mutex_lock((pthread_mutex_t *)&this->dbLock);
  while( true ) {
    sVar2 = std::queue<nsl::Message*,_std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>_>::
            size(&this->dbQueue);
    if (sVar2 != 0) break;
    pthread_cond_wait((pthread_cond_t *)&this->isEmpty,(pthread_mutex_t *)&this->dbLock);
  }
  ppMVar3 = std::queue<nsl::Message*,_std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>_>::
            front(&this->dbQueue);
  pMVar1 = *ppMVar3;
  std::queue<nsl::Message*,_std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>_>::pop
            (&this->dbQueue);
  this->mQueueSize = this->mQueueSize + -1;
  pthread_mutex_unlock((pthread_mutex_t *)&this->dbLock);
  return pMVar1;
}

// Address: 0x80a5a52
// Name: nsl::NSLDBThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:114
// Evidence: ev_c09249d09cda070e59f9577987076f6c29d3af3ce10a3c6d3b42891922be8e93
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void loop(NSLDBThread * this, void * temp) */

void __thiscall nsl::NSLDBThread::loop(NSLDBThread *this,void *temp)

{
  DBDispatcher *this_00;
  Message *this_01;
  CMsgCell *this_02;
  LPDBTR_HEADER pDVar1;
  CommonDataPool *this_03;
  int in_GS_OFFSET;
  
                    /* Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: DBDispatcher * pDbDispatcher@[???] */
  this_00 = Dispatchers::getDBDispatcher(&pApp->super_Dispatchers);
  do {
    do {
                    /* Unresolved local var: LPDBTR_HEADER pDbTr@[???] */
      this_01 = PopTransaction(this);
      this_02 = Message::getCellFromMessage(this_01);
      pDVar1 = CMsgCell::GetDBTr(this_02);
    } while (pDVar1->mbWillDelete == true);
    DBDispatcher::dispatch(this_00,this_01);
    pDVar1->mbWillDelete = true;
    this_03 = DataPools::getCommonDataPool(&pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    CommonDataPool::destroyMessage(this_03,this_01);
    this->mTransactionCntPerSec = this->mTransactionCntPerSec + 1;
  } while( true );
}

// Address: 0x80a5af9
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:139
// Evidence: ev_e8e6512417af6e71ed27383409f68907b1456fcbb5dfe1b8a46a799f25cabdb1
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

// Address: 0x80a5bbb
// Name: _GLOBAL__I__ZN3nsl11NSLDBThreadC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/NSLDBThread.cpp:139
// Evidence: ev_a00d062cc5e8a97a22493e52e8929c4ff2fedc74acbfb7a1b47bd534808d8ac0
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl11NSLDBThreadC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

