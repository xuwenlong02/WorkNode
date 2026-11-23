/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b9c00
// Name: nsl::LogSendThread::LogSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:18
// Evidence: ev_3ff866bd27ace596e0e6ca98b3d0b93ed5d3d3f1ca9a2c5350f396ebdfde902e
/* DWARF original prototype: void LogSendThread(LogSendThread * this) */

void __thiscall nsl::LogSendThread::LogSendThread(LogSendThread *this)

{
  ConInterface *pCVar1;
  
  Thread::Thread(&this->super_Thread);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__LogSendThread_08162898;
                    /* try { // try from 080b9c25 to 080b9c29 has its CatchHandler @ 080b9c83 */
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->mThreadLock);
                    /* try { // try from 080b9c33 to 080b9c37 has its CatchHandler @ 080b9c6b */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::deque(&this->mLogMessagePool);
                    /* try { // try from 080b9c3f to 080b9c43 has its CatchHandler @ 080b9c53 */
  pCVar1 = operator_new(0x30);
  this->mLogCon = pCVar1;
  return;
}

// Address: 0x80b9c9e
// Name: nsl::LogSendThread::~LogSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:32
// Evidence: ev_65178d7260081a5adabd43a8bc5fdec3ba2f836df4fc33aaac850887fb099c63
/* WARNING: Removing unreachable block (ram,0x080b9d16) */
/* DWARF original prototype: void ~LogSendThread(LogSendThread * this, int __in_chrg) */

void __thiscall nsl::LogSendThread::~LogSendThread(LogSendThread *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__LogSendThread_08162898;
                    /* try { // try from 080b9cb8 to 080b9cbc has its CatchHandler @ 080b9cbf */
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::~deque
            (&this->mLogMessagePool,in_stack_ffffffe8);
                    /* try { // try from 080b9ce0 to 080b9ce4 has its CatchHandler @ 080b9ce7 */
  TThreadLock<nsl::ThreadLock_linux>::~TThreadLock(&this->mThreadLock,in_stack_ffffffe8);
  Thread::~Thread(&this->super_Thread,in_stack_ffffffe8);
  return;
}

// Address: 0x80b9d28
// Name: nsl::LogSendThread::~LogSendThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:32
// Evidence: ev_1fc68eac409ee644996e6cb9fc1a98427ad0aca9a304df695d8d401b7920627a
/* DWARF original prototype: void ~LogSendThread(LogSendThread * this, int __in_chrg) */

void __thiscall nsl::LogSendThread::~LogSendThread(LogSendThread *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~LogSendThread(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80b9d46
// Name: nsl::LogSendThread::CheckLogServer
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:37
// Evidence: ev_ae81ca9ea4cd49d0f1ffdf05c0e152bd577bf9de20a10fbc2f6b4b431aa43c72
/* DWARF original prototype: void CheckLogServer(LogSendThread * this) */

void __thiscall nsl::LogSendThread::CheckLogServer(LogSendThread *this)

{
                    /* WARNING: Subroutine does not return */
  __assert_fail("false","LogSendThread.cpp",0x26,"void nsl::LogSendThread::CheckLogServer()");
}

// Address: 0x80b9d70
// Name: nsl::LogSendThread::GetLogServerIp
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:43
// Evidence: ev_7cc2a723ab3fee872994e3286df7b356c4a22bd2fa9d0639de37f6b450729bfb
/* DWARF original prototype: char * GetLogServerIp(LogSendThread * this) */

char * __thiscall nsl::LogSendThread::GetLogServerIp(LogSendThread *this)

{
  return this->mLogServerIp;
}

// Address: 0x80b9d7c
// Name: nsl::LogSendThread::GetLogServerPort
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:48
// Evidence: ev_f54d04bd7c78d19e4948d55ae42bc352c7c1854b36f5f5cc7ac57167914d8a3a
/* DWARF original prototype: int GetLogServerPort(LogSendThread * this) */

int __thiscall nsl::LogSendThread::GetLogServerPort(LogSendThread *this)

{
  return this->mLogServerPort;
}

// Address: 0x80b9d88
// Name: nsl::LogSendThread::SendLogMsg
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:53
// Evidence: ev_7e2e08401ba3bcd07728252471e10a7c280586b1980b005a4320bfdec2bf26a1
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void SendLogMsg(LogSendThread * this, char * buf, int len) */

void __thiscall nsl::LogSendThread::SendLogMsg(LogSendThread *this,char *buf,int len)

{
  TCPUser *u;
  DataPool *this_00;
  Message *local_28;
  PACKET_HEADER local_22;
  CMsgCell *local_10;
  
                    /* Unresolved local var: PCK_CS_POSTING_LOG pck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * pMsg@[???] */
  PCK_CS_POSTING_LOG::PCK_CS_POSTING_LOG((PCK_CS_POSTING_LOG *)&local_22);
  TThreadLock<nsl::ThreadLock_linux>::lock(&this->mThreadLock);
  u = this->mLogUser;
  this_00 = DataPools::getDataPool(&pApp->super_DataPools);
  local_28 = DataPool::getLogMessage(this_00,u);
  TThreadLock<nsl::ThreadLock_linux>::unlock(&this->mThreadLock);
  local_10 = Message::getCellFromMessage(local_28);
  CMsgCell::operator<<(local_10,&local_22);
  local_10 = Message::getCellFromMessage(local_28);
  CMsgCell::AttachStream(local_10,buf,len);
  CMsgCell::PAD(local_10);
  TThreadLock<nsl::ThreadLock_linux>::lock(&this->mThreadLock);
  std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::push_back
            (&this->mLogMessagePool,&local_28);
  TThreadLock<nsl::ThreadLock_linux>::unlock(&this->mThreadLock);
  return;
}

// Address: 0x80b9e64
// Name: nsl::LogSendThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:75
// Evidence: ev_685d8fd9666c0367e40cd7734c1dbac261558533e90fbb593cb960e21a887b54
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void loop(LogSendThread * this, void * temp) */

void __thiscall nsl::LogSendThread::loop(LogSendThread *this,void *temp)

{
  Message *pMVar1;
  bool bVar2;
  Message **ppMVar3;
  DataPool *pDVar4;
  int iVar5;
  TraceLog *this_00;
  Message *local_14;
  CMsgCell *local_10;
  
  while( true ) {
    while( true ) {
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
      TThreadLock<nsl::ThreadLock_linux>::lock(&this->mThreadLock);
      bVar2 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::empty
                        (&this->mLogMessagePool);
      if (!bVar2) break;
      TThreadLock<nsl::ThreadLock_linux>::unlock(&this->mThreadLock);
      TSystem<nsl::LinuxSystem>::sleep(1000);
    }
    ppMVar3 = std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::front
                        (&this->mLogMessagePool);
    local_14 = *ppMVar3;
    std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::pop_front(&this->mLogMessagePool);
    TThreadLock<nsl::ThreadLock_linux>::unlock(&this->mThreadLock);
    bVar2 = TCPUser::isAboutToDisconnect(this->mLogUser);
    if ((bVar2) || (bVar2 = TCPUser::isDisconnected(this->mLogUser), bVar2)) {
      bVar2 = true;
    }
    else {
      bVar2 = false;
    }
    pMVar1 = local_14;
    if (bVar2) break;
    local_10 = Message::getCellFromMessage(local_14);
    iVar5 = TCPUser::onWriteByCMsg(this->mLogUser,local_10);
    pMVar1 = local_14;
    if (iVar5 == 0) {
      Message::setOffDataTypeMask(local_14,0);
      Message::setOnDataTypeMask(local_14,0);
      iVar5 = CMsgCell::GetSize(local_10);
      this_00 = G_TraceLog();
      TraceLog::sysLog(this_00,7,&DAT_0816277c,iVar5);
      std::deque<nsl::Message*,_std::allocator<nsl::Message*>_>::push_front
                (&this->mLogMessagePool,&local_14);
      TSystem<nsl::LinuxSystem>::sleep(1000);
    }
    else {
      pDVar4 = DataPools::getDataPool(&pApp->super_DataPools);
      DataPool::destroyLogMessage(pDVar4,pMVar1);
    }
  }
  pDVar4 = DataPools::getDataPool(&pApp->super_DataPools);
  DataPool::destroyLogMessage(pDVar4,pMVar1);
  TSystem<nsl::LinuxSystem>::sleep(1000);
  return;
}

// Address: 0x80ba010
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:132
// Evidence: ev_7b107a35fd04a0e0befbe0ee0c0fe2234ab5c86e2b82a711f2704d501ef2a120
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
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

// Address: 0x80ba0d2
// Name: _GLOBAL__I__ZN3nsl13LogSendThreadC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/LogSendThread.cpp:132
// Evidence: ev_7c5b55e146cd7ea38c9ba8ef7c6d45b511e1060588f94a3774cd02df9721915a
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl13LogSendThreadC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

