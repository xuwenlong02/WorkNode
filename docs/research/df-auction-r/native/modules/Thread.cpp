/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b3c48
// Name: nsl::Thread::Thread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:9
// Evidence: ev_6698943742665949da4c8f34252ce5f01f0eb91d46811d377a63bef724f36882
/* DWARF original prototype: void Thread(Thread * this) */

void __thiscall nsl::Thread::Thread(Thread *this)

{
  this->_vptr_Thread = (_func_int_varargs **)&PTR__Thread_08161568;
  TThreadStateControl<nsl::TThreadLock<nsl::ThreadLock_Zero>_>::TThreadStateControl(&this->states_);
  this->handle_ = 0;
  this->id_ = 0;
  return;
}

// Address: 0x80b3c7c
// Name: nsl::Thread::~Thread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:15
// Evidence: ev_f04db21ebb259fddd115127088940d18195f63c3f55909b2259b2264715c50cc
/* WARNING: Removing unreachable block (ram,0x080b3d43) */
/* DWARF original prototype: void ~Thread(Thread * this, int __in_chrg) */

void __thiscall nsl::Thread::~Thread(Thread *this,int __in_chrg)

{
  bool bVar1;
  Exception *this_00;
  int in_stack_ffffffd8;
  
  this->_vptr_Thread = (_func_int_varargs **)&PTR__Thread_08161568;
                    /* try { // try from 080b3c97 to 080b3caa has its CatchHandler @ 080b3d0e */
  bVar1 = TThreadStateControl<nsl::TThreadLock<nsl::ThreadLock_Zero>_>::isStarted(&this->states_);
  if ((!bVar1) || (bVar1 = isTerminated(this), bVar1)) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  if (!bVar1) {
    TThreadStateControl<nsl::TThreadLock<nsl::ThreadLock_Zero>_>::~TThreadStateControl
              (&this->states_,in_stack_ffffffd8);
    return;
  }
  this_00 = (Exception *)__cxa_allocate_exception(0x200c);
                    /* try { // try from 080b3cdd to 080b3ce1 has its CatchHandler @ 080b3ce4 */
  Exception::Exception
            (this_00,
             "[Thread::~Thread] abnormal destruction. you should terminate the thread,first.");
                    /* WARNING: Subroutine does not return */
                    /* try { // try from 080b3d09 to 080b3d0d has its CatchHandler @ 080b3d0e */
  __cxa_throw(this_00,&Exception::typeinfo,0);
}

// Address: 0x80b3d56
// Name: nsl::Thread::~Thread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:15
// Evidence: ev_43ef583ba69b39e5f9e430e8380d69a1fa6d5caa56a1a5e932a25a6e90ccc31c
/* DWARF original prototype: void ~Thread(Thread * this, int __in_chrg) */

void __thiscall nsl::Thread::~Thread(Thread *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~Thread(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80b3d74
// Name: nsl::Thread::begin
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:56
// Evidence: ev_247f2eaed60a74ab1ed3ea60c216c796aee50935ea0a78b50f54beb539d120e5
/* DWARF original prototype: bool begin(Thread * this) */

bool __thiscall nsl::Thread::begin(Thread *this)

{
  int iVar1;
  Exception *this_00;
  
  TThreadStateControl<nsl::TThreadLock<nsl::ThreadLock_Zero>_>::setStarted(&this->states_);
  iVar1 = pthread_create(&this->handle_,(pthread_attr_t *)0x0,proxyLoop,this);
  this->id_ = iVar1;
  if (this->id_ < 0) {
    this_00 = (Exception *)__cxa_allocate_exception(0x200c);
                    /* try { // try from 080b3ddb to 080b3ddf has its CatchHandler @ 080b3de2 */
    Exception::Exception(this_00,"[Thread::begin] can\'t begin thread");
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&Exception::typeinfo,0);
  }
  return true;
}

// Address: 0x80b3e20
// Name: nsl::Thread::proxyLoop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:69
// Evidence: ev_51b20c916b31181c8350084bf534d678fd82a2270f44767b49fd216b71be54fb
void * nsl::Thread::proxyLoop(void *temp)

{
                    /* Unresolved local var: Thread * inst@[???] */
  (**(code **)(*(int *)temp + 8))(temp,temp);
  return (void *)0x0;
}

// Address: 0x80b3e4c
// Name: nsl::Thread::waitForTerminated
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:79
// Evidence: ev_ee77041a8379253d3960b9965df1bd1f7d466cee44d44a73c3ef229363d32cfa
/* DWARF original prototype: void waitForTerminated(Thread * this, int nTimeSleep) */

void __thiscall nsl::Thread::waitForTerminated(Thread *this,int nTimeSleep)

{
  bool bVar1;
  
  setTerminate(this);
  while( true ) {
    bVar1 = isTerminated(this);
    if (bVar1) break;
    TSystem<nsl::LinuxSystem>::sleep(nTimeSleep);
  }
  return;
}

// Address: 0x80b3e7e
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:87
// Evidence: ev_a9f4b0365e9154bc4ff2def0ef4d57e0d7df1158891fbce35eeac61fb1a3f4ba
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b3ebe
// Name: _GLOBAL__I__ZN3nsl6ThreadC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Thread.cpp:87
// Evidence: ev_9e71d9301bc8d6fda5b2363792e6be5f2ab268f37f867e3ea86d2c05ca97e682
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl6ThreadC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

