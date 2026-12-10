/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a9408
// Name: nsl::Threads::getScopedLittleWorkIdx
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:35
// Evidence: ev_8317f1b88d55b5754051f54a2f8bea6d9dec5cb0bc2d7380a814ba187275e165
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: int getScopedLittleWorkIdx(Threads * this, int start, int end) */

int __thiscall nsl::Threads::getScopedLittleWorkIdx(Threads *this,int start,int end)

{
  size_t sVar1;
  int local_18;
  size_t local_14;
  int local_10;
  
                    /* Unresolved local var: int ret@[???]
                       Unresolved local var: uint most_little_queue_size@[???] */
  local_18 = start;
  local_14 = std::
             queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
             ::size(&this->threadWork_[start]->orderQueue);
                    /* Unresolved local var: int i@[???] */
  for (local_10 = start; local_10 < end; local_10 = local_10 + 1) {
    sVar1 = std::
            queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
            ::size(&this->threadWork_[local_10]->orderQueue);
    if (sVar1 < local_14) {
      local_14 = std::
                 queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
                 ::size(&this->threadWork_[local_10]->orderQueue);
      local_18 = local_10;
    }
  }
  return local_18;
}

// Address: 0x80a9488
// Name: nsl::Threads::setMostLittleQueue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:53
// Evidence: ev_cd0d2c50627f58851896a12baf08e6b0aba8c922865e88a4e615e2ab40604c0b
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void setMostLittleQueue(Threads * this) */

void __thiscall nsl::Threads::setMostLittleQueue(Threads *this)

{
  size_t sVar1;
  size_t local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: int compare@[???]
                       Unresolved local var: int most_little_queue@[???] */
  local_18 = std::
             queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
             ::size(&this->threadWork_[0]->orderQueue);
                    /* Unresolved local var: int i@[???] */
  for (local_14 = 1; local_14 < this->mWorkThreadNum; local_14 = local_14 + 1) {
    sVar1 = std::
            queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
            ::size(&this->threadWork_[local_14]->orderQueue);
    if ((int)sVar1 < (int)local_18) {
      this->mMostLittleOrderQueue = local_14;
      local_18 = sVar1;
    }
  }
  local_18 = std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::
             size(&this->threadTCPSend_[0]->sendQueue);
                    /* Unresolved local var: int i@[???] */
  for (local_10 = 1; local_10 < 1; local_10 = local_10 + 1) {
    sVar1 = std::queue<nsl::TCPUser*,_std::deque<nsl::TCPUser*,_std::allocator<nsl::TCPUser*>_>_>::
            size(&this->threadTCPSend_[local_10]->sendQueue);
    if ((int)sVar1 < (int)local_18) {
      this->mMostLittleSendQueue = local_10;
      local_18 = sVar1;
    }
  }
  return;
}

// Address: 0x80a954e
// Name: nsl::ServiceFactory::setTick
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:89
// Evidence: ev_96b903e3bd5f1d0c019a2bce180ecfa46f378949056a16afbfa503ccf760c0fa
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void setTick(ServiceFactory * this) */

void __thiscall nsl::ServiceFactory::setTick(ServiceFactory *this)

{
  __int64 _Var1;
  
  _Var1 = get_ms_tick();
  this->tick_ = _Var1;
  return;
}

// Address: 0x80a956a
// Name: nsl::ServiceFactory::getTick
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:98
// Evidence: ev_9cb55e86e1cc0518167a1fdc8c906b28af8e23fdc0e8577ab29a02b32a253da0
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: __int64 getTick(ServiceFactory * this) */

__int64 __thiscall nsl::ServiceFactory::getTick(ServiceFactory *this)

{
  return this->tick_;
}

// Address: 0x80a957e
// Name: nsl::ServiceFactory::ServiceFactory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:105
// Evidence: ev_3e5a6dc0aaf58f25dbef2963fb7396e26c6a8febbb9b90934e47754e8ffe99ec
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void ServiceFactory(ServiceFactory * this, char * _ServiceFactoryName,
   char * _ServiceConfigName) */

void __thiscall
nsl::ServiceFactory::ServiceFactory
          (ServiceFactory *this,char *_ServiceFactoryName,char *_ServiceConfigName)

{
  int iVar1;
  int iVar2;
  char *__src;
  char local_1c [7];
  allocator<char> local_15;
  string local_14;
  int local_10;
  
  PortInfo::PortInfo(&this->super_PortInfo);
  Dispatchers::Dispatchers(&this->super_Dispatchers);
  Threads::Threads(&this->super_Threads);
  DataPools::DataPools(&this->super_DataPools);
  Reactor::Reactor(&this->super_Reactor);
                    /* try { // try from 080a95d4 to 080a95f8 has its CatchHandler @ 080a981a */
  EncyptTools::EncyptTools(&this->super_EncyptTools);
  IActiveConManager::IActiveConManager(&this->super_IActiveConManager);
  IHandlers::IHandlers(&this->super_IHandlers);
                    /* try { // try from 080a9604 to 080a9608 has its CatchHandler @ 080a9800 */
  DBConnections::DBConnections(&this->super_DBConnections);
                    /* Unresolved local var: string serviceConfigName@[???]
                       Unresolved local var: int size@[???] */
                    /* try { // try from 080a960f to 080a9639 has its CatchHandler @ 080a97e6 */
  setTick(this);
  printf("_ServiceFactoryName-%s\n",_ServiceFactoryName);
  printf("_ServiceConfigName-%s\n",_ServiceConfigName);
  std::allocator<char>::allocator();
                    /* try { // try from 080a9659 to 080a965d has its CatchHandler @ 080a9660 */
  std::string::string(local_1c,_ServiceConfigName,(allocator *)&local_15);
  std::allocator<char>::~allocator(&local_15);
                    /* try { // try from 080a9699 to 080a9701 has its CatchHandler @ 080a97d1 */
  iVar1 = std::string::find_last_of(local_1c,0x815fec8);
  iVar2 = std::string::find_last_of(local_1c,0x815feca);
  local_10 = (iVar1 - iVar2) + -1;
  std::string::find_last_of(local_1c,0x815feca);
  std::string::substr((uint)&local_14,(uint)local_1c);
                    /* try { // try from 080a9712 to 080a9716 has its CatchHandler @ 080a9719 */
  std::string::operator=(local_1c,&local_14);
                    /* try { // try from 080a9737 to 080a97a6 has its CatchHandler @ 080a97d1 */
  std::string::~string(&local_14);
  memset(this->ServiceFactoryName,0,0x15);
  memset(this->ServiceConfigName,0,0x51);
  strncpy(this->ServiceFactoryName,_ServiceFactoryName,0x14);
  __src = (char *)std::string::c_str();
  strncpy(this->ServiceConfigName,__src,0x50);
                    /* try { // try from 080a97ca to 080a97ce has its CatchHandler @ 080a97e6 */
  std::string::~string(local_1c);
  return;
}

// Address: 0x80a9842
// Name: nsl::ServiceFactory::~ServiceFactory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:137
// Evidence: ev_3709a5b859ad23291d652e269682fb89b1b3b29c6c4ceb610ed51f6933a886fb
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void ~ServiceFactory(ServiceFactory * this, int __in_chrg) */

void __thiscall nsl::ServiceFactory::~ServiceFactory(ServiceFactory *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
                    /* try { // try from 080a9855 to 080a9859 has its CatchHandler @ 080a985c */
  DBConnections::~DBConnections(&this->super_DBConnections,in_stack_ffffffe8);
                    /* try { // try from 080a9881 to 080a9885 has its CatchHandler @ 080a9888 */
  IHandlers::~IHandlers(&this->super_IHandlers,in_stack_ffffffe8);
  Reactor::~Reactor(&this->super_Reactor,in_stack_ffffffe8);
  return;
}

// Address: 0x80a98bc
// Name: nsl::ServiceFactory::startup
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:149
// Evidence: ev_d1e01a4f9e935d7009d2587510c7c3eac635c1902acb5e72daa9f39bce8f3b12
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: int startup(ServiceFactory * this) */

int __thiscall nsl::ServiceFactory::startup(ServiceFactory *this)

{
  LogSendThread *pLogSendThread;
  bool bVar1;
  size_t sVar2;
  TraceLog *pTVar3;
  DataPool *this_00;
  Script *pSVar4;
  int iVar5;
  TCPSendThread *pTVar6;
  ActiveConManager *this_01;
  TimerThread *this_02;
  TCPThread *this_03;
  NSLDBThread *pNVar7;
  TCPDispatcher *this_04;
  InterDispatcher *this_05;
  DBDispatcher *this_06;
  WorkThread *this_07;
  pair<const_int,_nsl::INetWorkHandler*> *ppVar8;
  pair<const_int,_nsl::IDBHandler*> *ppVar9;
  pair<const_int,_nsl::IInterHandler*> *ppVar10;
  map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
  *pmVar11;
  map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
  *pmVar12;
  _Base_ptr local_40 [2];
  _Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_> local_38;
  _Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_> local_34;
  _Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_> local_30;
  map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
  local_2c;
  
                    /* Unresolved local var: int ret@[???] */
  puts(&DAT_0815fecc);
  sVar2 = std::
          map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
          ::size(&(this->super_IHandlers).mInterHandlers);
  printf("%d\n",sVar2);
  local_2c._M_t._M_impl._M_header._M_color = _S_red;
  pTVar3 = G_TraceLog();
  local_2c._M_t._M_impl._M_header._M_color =
       TraceLog::init(pTVar3,this->ServiceFactoryName,this->ServiceConfigName);
  if (-1 < (int)local_2c._M_t._M_impl._M_header._M_color) {
    this_00 = operator_new(0x2c);
                    /* try { // try from 080a9947 to 080a994b has its CatchHandler @ 080a994e */
    DataPool::DataPool(this_00);
    (this->super_DataPools).dataPool_ = this_00;
    pSVar4 = G_Script();
    iVar5 = Script::findIntValue(pSVar4,0,5);
    PortInfo::setUDPPort(&this->super_PortInfo,iVar5);
    pSVar4 = G_Script();
    iVar5 = Script::findIntValue(pSVar4,0,4);
    PortInfo::setTCPPort(&this->super_PortInfo,iVar5);
    pSVar4 = G_Script();
    iVar5 = Script::findIntValue(pSVar4,0,10);
    TCPSocket::SetRecvBufSize(iVar5);
    pSVar4 = G_Script();
    iVar5 = Script::findIntValue(pSVar4,0,0xb);
    TCPSocket::SetSendBufSize(iVar5);
    sVar2 = std::
            map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
            ::size(&(this->super_IHandlers).mInterHandlers);
    printf("%d\n",sVar2);
    pTVar6 = operator_new(0x8c);
                    /* try { // try from 080a9a43 to 080a9a47 has its CatchHandler @ 080a9a4a */
    TCPSendThread::TCPSendThread(pTVar6);
    (this->super_Threads).threadTCPSend_[0] = pTVar6;
    puts(&DAT_0815feed);
    this_01 = operator_new(0x74);
                    /* try { // try from 080a9a89 to 080a9a8d has its CatchHandler @ 080a9a90 */
    ActiveConManager::ActiveConManager(this_01);
    (this->super_IActiveConManager).activeConManager_ = this_01;
    puts(&DAT_0815ff08);
    this_02 = operator_new(0x8c);
                    /* try { // try from 080a9ad2 to 080a9ad6 has its CatchHandler @ 080a9ad9 */
    TimerThread::TimerThread(this_02);
    (this->super_Threads).threadTimer_ = this_02;
    puts(&DAT_0815ff21);
    pLogSendThread = (this->super_Threads).logSendThread_;
    pTVar3 = G_TraceLog();
    TraceLog::setLogSendThread(pTVar3,pLogSendThread);
    puts(&DAT_0815ff3a);
    this_03 = operator_new(0x18);
                    /* try { // try from 080a9b3b to 080a9b3f has its CatchHandler @ 080a9b42 */
    TCPThread::TCPThread(this_03);
    (this->super_Threads).threadTCP_ = this_03;
    iVar5 = PortInfo::getTCPPort(&this->super_PortInfo);
    TCPThread::setPort((this->super_Threads).threadTCP_,iVar5);
    puts(&DAT_0815ff51);
    puts(&DAT_0815ff68);
    pNVar7 = operator_new(0xbc);
                    /* try { // try from 080a9baa to 080a9bae has its CatchHandler @ 080a9bb1 */
    NSLDBThread::NSLDBThread(pNVar7);
    (this->super_Threads).threadDB_[0] = pNVar7;
    puts(&DAT_0815ff81);
    this_04 = operator_new(8);
    TCPDispatcher::TCPDispatcher(this_04);
    (this->super_Dispatchers).dispatcherTCP = this_04;
    puts("TCPDispatcher has been created...");
    this_05 = operator_new(1);
    InterDispatcher::InterDispatcher(this_05);
    (this->super_Dispatchers).mpInterDispatcher = this_05;
    puts("InterDispatcher has been created...");
    this_06 = operator_new(1);
    DBDispatcher::DBDispatcher(this_06);
    (this->super_Dispatchers).dispatcherDB = this_06;
    puts(&DAT_0815ffe4);
    puts(&DAT_0815fffe);
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,0,&DAT_0815fffe);
    (this->super_Threads).mWorkThreadNum = 1;
                    /* Unresolved local var: int i@[???] */
    for (local_2c._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
        (int)local_2c._M_t._M_impl._M_header._M_parent < (this->super_Threads).mWorkThreadNum;
        local_2c._M_t._M_impl._M_header._M_parent =
             (_Base_ptr)((int)&(local_2c._M_t._M_impl._M_header._M_parent)->_M_color + 1)) {
      this_07 = operator_new(200);
                    /* try { // try from 080a9cb7 to 080a9cbb has its CatchHandler @ 080a9cbe */
      WorkThread::WorkThread(this_07,(int)local_2c._M_t._M_impl._M_header._M_parent);
      (this->super_Threads).threadWork_[(int)local_2c._M_t._M_impl._M_header._M_parent] = this_07;
      Thread::begin(&(this->super_Threads).threadWork_
                     [(int)local_2c._M_t._M_impl._M_header._M_parent]->super_Thread);
      printf(&DAT_08160016,local_2c._M_t._M_impl._M_header._M_parent);
    }
    TSystem<nsl::LinuxSystem>::sleep(2000);
    printf(&DAT_08160034,(this->super_Threads).threadDB_[0]);
    Thread::begin(&(this->super_Threads).threadDB_[0]->super_Thread);
    pNVar7 = (this->super_Threads).threadDB_[0];
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,0,&DAT_08160053,pNVar7);
    Thread::begin(&(this->super_Threads).threadTCPSend_[0]->super_Thread);
    pTVar6 = (this->super_Threads).threadTCPSend_[0];
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,0,&DAT_08160074,pTVar6);
    Thread::begin(&((this->super_Threads).threadTimer_)->super_Thread);
    printf(&DAT_08160094,(this->super_Threads).threadTimer_);
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_> iter@[???] */
    std::_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_>::_Rb_tree_iterator
              (&local_30);
    std::
    map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
    ::begin((map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
             *)local_40);
    local_30._M_node = local_40[0];
    while( true ) {
      std::
      map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
      ::end(&local_2c);
      bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_>::operator!=
                        (&local_30,
                         (_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_> *)
                         &local_2c);
      if (!bVar1) break;
      ppVar8 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_>::operator->
                         (&local_30);
      (*(ppVar8->second->super_IHandler)._vptr_IHandler[2])(ppVar8->second);
      std::_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_>::operator++(&local_30);
    }
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_> iter@[???] */
    std::_Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_>::_Rb_tree_iterator(&local_34);
    pmVar11 = &(this->super_IHandlers).mDBHandlers;
    std::
    map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
    ::begin((map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
             *)local_40);
    local_34._M_node = local_40[0];
    ppVar9 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_>::operator->(&local_34);
    (*(ppVar9->second->super_IHandler)._vptr_IHandler[2])(ppVar9->second,pmVar11);
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_> iter@[???] */
    std::_Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_>::_Rb_tree_iterator(&local_38)
    ;
    bVar1 = std::
            map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
            ::empty(&(this->super_IHandlers).mInterHandlers);
    if (!bVar1) {
      pmVar12 = &(this->super_IHandlers).mInterHandlers;
      std::
      map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
      ::begin((map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
               *)local_40);
      local_38._M_node = local_40[0];
      ppVar10 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_>::operator->
                          (&local_38);
      (*(ppVar10->second->super_IHandler)._vptr_IHandler[2])(ppVar10->second,pmVar12);
    }
                    /* Unresolved local var: int i@[???] */
    for (local_2c._M_t._M_impl._M_header._M_left = (_Base_ptr)0x0;
        (int)local_2c._M_t._M_impl._M_header._M_left < (this->super_IHandlers).mTimeHandlerNum;
        local_2c._M_t._M_impl._M_header._M_left =
             (_Base_ptr)((int)&(local_2c._M_t._M_impl._M_header._M_left)->_M_color + 1)) {
      (*((this->super_Threads).threadWork_[(int)&local_2c._M_t._M_impl._M_header._M_left[3]._M_left]
        ->super_Thread)._vptr_Thread[2])
                ((this->super_Threads).threadWork_
                 [(int)&local_2c._M_t._M_impl._M_header._M_left[3]._M_left]);
    }
    Thread::begin(&((this->super_Threads).threadTCP_)->super_Thread);
    printf(&DAT_081600ae,(this->super_Threads).threadTCP_);
    puts("------------------------------------------");
    puts("-\t\tServer Frame Start Ver1.0       -");
    puts("------------------------------------------");
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,5,"----------------------------------------------------------");
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,5,"-\t\tServer Frame Start Ver1.0 \t\t\t\t    -");
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,5,"----------------------------------------------------------");
    pTVar3 = G_TraceLog();
    bVar1 = TraceLog::checkLogServer(pTVar3);
    if (bVar1) {
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,0,"checkLogServer(), write_to_logserver is true");
    }
    else {
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,0,"checkLogServer(), write_to_logserver is false");
    }
  }
  return local_2c._M_t._M_impl._M_header._M_color;
}

// Address: 0x80aa03c
// Name: nsl::ServiceFactory::shutdown
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:373
// Evidence: ev_d516dea0299b6a7dd52a918d21356c39736d13db95f67c095318d36c5e56820c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void shutdown(ServiceFactory * this) */

void __thiscall nsl::ServiceFactory::shutdown(ServiceFactory *this)

{
  bool bVar1;
  pair<const_int,_nsl::DBConnection*> *ppVar2;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_> local_10 [3];
  
  if (this != (ServiceFactory *)0x0) {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_> dbConnIter@[???]
                        */
    std::_Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_>::_Rb_tree_iterator(&local_14);
    std::
    map<int,_nsl::DBConnection*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::DBConnection*>_>_>
    ::begin((map<int,_nsl::DBConnection*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::DBConnection*>_>_>
             *)local_20);
    local_14._M_node = local_20[0];
    while( true ) {
      std::
      map<int,_nsl::DBConnection*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::DBConnection*>_>_>
      ::end((map<int,_nsl::DBConnection*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::DBConnection*>_>_>
             *)local_10);
      bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_>::operator!=
                        (&local_14,local_10);
      if (!bVar1) break;
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_>::operator->
                         (&local_14);
      DBConnection::close(ppVar2->second);
      std::_Rb_tree_iterator<std::pair<const_int,_nsl::DBConnection*>_>::operator++(&local_14);
    }
  }
  return;
}

// Address: 0x80aa0ce
// Name: nsl::IHandlers::getNetWorkHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:389
// Evidence: ev_cae748d5caacc23ecabd512a6dae8e0d3dfc3212d5e36f1eb5f0937153cd9563
/* DWARF original prototype: INetWorkHandler * getNetWorkHandler(IHandlers * this, int category) */

INetWorkHandler * __thiscall nsl::IHandlers::getNetWorkHandler(IHandlers *this,int category)

{
  bool bVar1;
  INetWorkHandler **ppIVar2;
  INetWorkHandler *pIVar3;
  _Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_> local_10 [3];
  
                    /* Unresolved local var: NetworkHandlerIter iter@[???] */
  std::
  map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
  ::find((map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
          *)&local_14,(int *)this);
  std::
  map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
  ::end((map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::INetWorkHandler*>_>::operator!=
                    (&local_14,local_10);
  if (bVar1) {
    ppIVar2 = std::
              map<int,_nsl::INetWorkHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::INetWorkHandler*>_>_>
              ::operator[](&this->mNetWorkHandlers,&category);
    pIVar3 = *ppIVar2;
  }
  else {
    pIVar3 = (INetWorkHandler *)0x0;
  }
  return pIVar3;
}

// Address: 0x80aa138
// Name: nsl::IHandlers::getInterHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:402
// Evidence: ev_46cc8ac0ace1058f65071ae9b53d26b9be274940679e523ca842041b437362ea
/* DWARF original prototype: IInterHandler * getInterHandler(IHandlers * this, int category) */

IInterHandler * __thiscall nsl::IHandlers::getInterHandler(IHandlers *this,int category)

{
  bool bVar1;
  IInterHandler **ppIVar2;
  IInterHandler *pIVar3;
  _Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_> local_10 [3];
  
                    /* Unresolved local var: InterHandlerIter iter@[???] */
  std::
  map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
  ::find((map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
          *)&local_14,(int *)&this->mInterHandlers);
  std::
  map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
  ::end((map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::IInterHandler*>_>::operator!=
                    (&local_14,local_10);
  if (bVar1) {
    ppIVar2 = std::
              map<int,_nsl::IInterHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IInterHandler*>_>_>
              ::operator[](&this->mInterHandlers,&category);
    pIVar3 = *ppIVar2;
  }
  else {
    pIVar3 = (IInterHandler *)0x0;
  }
  return pIVar3;
}

// Address: 0x80aa1ac
// Name: nsl::IHandlers::getDBHandler
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:415
// Evidence: ev_19c606f8f8947509aa41c26d71b5c8eefb0bd9633c4499bdc667808126bc5275
/* DWARF original prototype: IDBHandler * getDBHandler(IHandlers * this, int category) */

IDBHandler * __thiscall nsl::IHandlers::getDBHandler(IHandlers *this,int category)

{
  bool bVar1;
  IDBHandler **ppIVar2;
  IDBHandler *pIVar3;
  _Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_> local_10 [3];
  
                    /* Unresolved local var: DBHandlerIter iter@[???] */
  std::
  map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
  ::find((map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
          *)&local_14,(int *)&this->mDBHandlers);
  std::
  map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
  ::end((map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_nsl::IDBHandler*>_>::operator!=
                    (&local_14,local_10);
  if (bVar1) {
    ppIVar2 = std::
              map<int,_nsl::IDBHandler*,_std::less<int>,_std::allocator<std::pair<const_int,_nsl::IDBHandler*>_>_>
              ::operator[](&this->mDBHandlers,&category);
    pIVar3 = *ppIVar2;
  }
  else {
    pIVar3 = (IDBHandler *)0x0;
  }
  return pIVar3;
}

// Address: 0x80aa21f
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:428
// Evidence: ev_48a535ca7a75e8d4946cf678c77730969d3bda4cb99d367a345453b47f5c1463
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
    if (nsl::GlobalInstance<nsl::ConfigLoader>::sync == '\0') {
      nsl::GlobalInstance<nsl::ConfigLoader>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::ConfigLoader>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::ConfigLoader>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::ActiveNetClose>::sync == '\0') {
      nsl::GlobalInstance<nsl::ActiveNetClose>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::ActiveNetClose>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::ActiveNetClose>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80aa35b
// Name: _GLOBAL__I__ZN3nsl10configpathE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceFactory.cpp:428
// Evidence: ev_838a62079607fba40c8a71abf576762e22c1f43e31075f855ecc85638f141da0
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl10configpathE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

