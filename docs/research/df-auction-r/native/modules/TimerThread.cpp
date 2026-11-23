/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b4040
// Name: nsl::TimerThread::TimerThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:8
// Evidence: ev_e046c3957e21edf10ce92cf5a80c3cdf366a071e75fb434da1d2299a0ab8d6a4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void TimerThread(TimerThread * this) */

void __thiscall nsl::TimerThread::TimerThread(TimerThread *this)

{
  deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_> *__c;
  deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_> local_34;
  
  Thread::Thread(&this->super_Thread);
                    /* try { // try from 080b405c to 080b4060 has its CatchHandler @ 080b40e1 */
  TimeManager::TimeManager(&this->super_TimeManager);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__TimerThread_08161710;
                    /* try { // try from 080b4070 to 080b4074 has its CatchHandler @ 080b40c9 */
  std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>::deque(&local_34);
  __c = &local_34;
                    /* try { // try from 080b4085 to 080b4089 has its CatchHandler @ 080b408c */
  std::queue<nsl::ITimeEntity*,_std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>_>
  ::queue(&this->timeReqQueue,__c);
                    /* try { // try from 080b40a7 to 080b40ab has its CatchHandler @ 080b40c9 */
  std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>::~deque(&local_34,(int)__c);
  pthread_mutex_init((pthread_mutex_t *)&this->timerLock,(pthread_mutexattr_t *)0x0);
  return;
}

// Address: 0x80b40fc
// Name: nsl::TimerThread::PushTimeReqEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:30
// Evidence: ev_0c7358e43e9d35edb2259236b04b644c2df00696cd3704326c6b99325c1d0ed9
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PushTimeReqEvent(TimerThread * this, ITimeEntity * pTEvent) */

void __thiscall nsl::TimerThread::PushTimeReqEvent(TimerThread *this,ITimeEntity *pTEvent)

{
  int iVar1;
  TraceLog *this_00;
  
  pthread_mutex_lock((pthread_mutex_t *)&this->timerLock);
  std::queue<nsl::ITimeEntity*,_std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>_>
  ::push(&this->timeReqQueue,&pTEvent);
  iVar1 = pTEvent->proc_id;
  this_00 = G_TraceLog();
  TraceLog::sysLog(this_00,8,"TEVENT PUSH ID=%d",iVar1);
  pthread_mutex_unlock((pthread_mutex_t *)&this->timerLock);
  return;
}

// Address: 0x80b4162
// Name: nsl::TimerThread::PopTimeReqEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:61
// Evidence: ev_095fbf9d7d5218f32d7b436185d87cf4e7fef8efb7e93c455dc7cbca03224e09
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: ITimeEntity * PopTimeReqEvent(TimerThread * this) */

ITimeEntity * __thiscall nsl::TimerThread::PopTimeReqEvent(TimerThread *this)

{
  size_t sVar1;
  ITimeEntity *ent;
  ITimeEntity **ppIVar2;
  TraceLog *this_00;
  
                    /* Unresolved local var: ITimeEntity * tevent@[???] */
  pthread_mutex_lock((pthread_mutex_t *)&this->timerLock);
  sVar1 = std::
          queue<nsl::ITimeEntity*,_std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>_>
          ::size(&this->timeReqQueue);
  if (sVar1 == 0) {
    pthread_mutex_unlock((pthread_mutex_t *)&this->timerLock);
    ent = (ITimeEntity *)0x0;
  }
  else {
    ppIVar2 = std::
              queue<nsl::ITimeEntity*,_std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>_>
              ::front(&this->timeReqQueue);
    ent = *ppIVar2;
    if (ent->bWillDelete == false) {
      this_00 = G_TraceLog();
      TraceLog::sysLog(this_00,8,"11Time Event Delete!!!!\n");
      TimeManager::delete2PeriodQueue(&this->super_TimeManager,ent);
    }
    else {
      TimeManager::insert2PeriodQueue(&this->super_TimeManager,ent);
    }
    std::
    queue<nsl::ITimeEntity*,_std::deque<nsl::ITimeEntity*,_std::allocator<nsl::ITimeEntity*>_>_>::
    pop(&this->timeReqQueue);
    pthread_mutex_unlock((pthread_mutex_t *)&this->timerLock);
  }
  return ent;
}

// Address: 0x80b422e
// Name: nsl::TimerThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:209
// Evidence: ev_2fccadf2b25745d96995da0eb0a08dcfef8e517efe1381f96fc5cfd761ec106f
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void loop(TimerThread * this, void * temp) */

void __thiscall nsl::TimerThread::loop(TimerThread *this,void *temp)

{
  uint uVar1;
  uint uVar2;
  uint uVar3;
  int iVar4;
  
  do {
    while( true ) {
                    /* Unresolved local var: __int64 startTime@[???]
                       Unresolved local var: __int64 endTime@[???]
                       Unresolved local var: __int64 elapsedTime@[???] */
      uVar1 = time((time_t *)0x0);
      PopTimeReqEvent(this);
      TimeManager::onTime(&this->super_TimeManager);
      uVar2 = time((time_t *)0x0);
      uVar3 = uVar2 - uVar1;
      iVar4 = (((int)uVar2 >> 0x1f) - ((int)uVar1 >> 0x1f)) - (uint)(uVar2 < uVar1);
      if ((iVar4 != 0) || (0x14 < uVar3)) break;
      if ((int)(0x14 - uVar3) < 0) {
        TSystem<nsl::LinuxSystem>::sleep(0);
        printf(&DAT_08161623,0x14 - uVar3);
      }
      else {
        TSystem<nsl::LinuxSystem>::sleep(0x14 - uVar3);
      }
    }
    puts("TimerThread spent more time than NEXT_CHECK_TIME");
    printf("Elapsed Time: %lld\n",uVar3,iVar4);
    uVar1 = RBTree<int,_nsl::ITimeEntity*,_1024>::Size(&(this->super_TimeManager).timePeriodMap);
    printf("Map size: %d\n",uVar1);
  } while( true );
}

// Address: 0x80b434a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:322
// Evidence: ev_5a9f30e6d3490237c1eb16a1a62c2cf86a16629db09e018c1d099d99c5344840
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

// Address: 0x80b440c
// Name: _GLOBAL__I__ZN3nsl11TimerThreadC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/TimerThread.cpp:322
// Evidence: ev_5dd7142bfe57923ac1dc398835dc999555074f39f21c959e9acab29a2aaaf276
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl11TimerThreadC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

