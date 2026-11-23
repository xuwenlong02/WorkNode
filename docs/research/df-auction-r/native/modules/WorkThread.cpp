/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b6cf0
// Name: nsl::WorkThread::WorkThread
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:38
// Evidence: ev_490a473de175b89a472772dbb00097142bbb4ecff6f8607f9de82f7577bac176
/* DWARF original prototype: void WorkThread(WorkThread * this, int id) */

void __thiscall nsl::WorkThread::WorkThread(WorkThread *this,int id)

{
  object_pool<nsl::Message,_boost::default_user_allocator_new_delete> *this_00;
  deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_> *__c;
  deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_> local_44;
  
  Thread::Thread(&this->super_Thread);
  (this->super_Thread)._vptr_Thread = (_func_int_varargs **)&PTR__WorkThread_08162060;
                    /* try { // try from 080b6d13 to 080b6d17 has its CatchHandler @ 080b6e07 */
  std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>::deque(&local_44);
  __c = &local_44;
                    /* try { // try from 080b6d28 to 080b6d2c has its CatchHandler @ 080b6d2f */
  std::
  queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
  ::queue(&this->orderQueue,__c);
                    /* try { // try from 080b6d4d to 080b6d51 has its CatchHandler @ 080b6e07 */
  std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>::~deque
            (&local_44,(int)__c);
                    /* try { // try from 080b6d59 to 080b6d5d has its CatchHandler @ 080b6def */
  this_00 = operator_new(0x1c);
                    /* try { // try from 080b6d75 to 080b6d79 has its CatchHandler @ 080b6d7c */
  boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::object_pool
            (this_00,0x800,0);
  this->OrderPool = this_00;
  this->mId = id;
  pthread_mutex_init((pthread_mutex_t *)&this->workerLock,(pthread_mutexattr_t *)0x0);
  pthread_cond_init((pthread_cond_t *)&this->isEmpty,(pthread_condattr_t *)0x0);
  this->mQueueSize = 0;
  this->mTransactionCntPerSec = 0;
  return;
}

// Address: 0x80b6e22
// Name: nsl::WorkThread::SetArea
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:65
// Evidence: ev_e31c94d751a4d5dcf9a865c6dc951550c44c4ac3f148e984a9f004cd52a95c7e
/* DWARF original prototype: void SetArea(WorkThread * this, IArea * pArea) */

void __thiscall nsl::WorkThread::SetArea(WorkThread *this,IArea *pArea)

{
  this->mpArea = pArea;
  return;
}

// Address: 0x80b6e30
// Name: nsl::WorkThread::createOrderPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:71
// Evidence: ev_df4c116c2b62f8b02c89f455369aaa74cdf8a6a32bfde293ca57b7246655c744
/* DWARF original prototype: Message * createOrderPool(WorkThread * this) */

Message * __thiscall nsl::WorkThread::createOrderPool(WorkThread *this)

{
  Message *this_00;
  
                    /* Unresolved local var: Message * msg@[???] */
  this_00 = boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::construct
                      (this->OrderPool);
  if (this_00 != (Message *)0x0) {
    Message::initialize(this_00);
  }
  return this_00;
}

// Address: 0x80b6e5e
// Name: nsl::WorkThread::destroyOrderPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:82
// Evidence: ev_a6c27fdbc220a5fe29c4f7ca065588761eecbbddfa458cef3b0ac079a062bbc6
/* DWARF original prototype: void destroyOrderPool(WorkThread * this, Message * msg) */

void __thiscall nsl::WorkThread::destroyOrderPool(WorkThread *this,Message *msg)

{
  boost::object_pool<nsl::Message,_boost::default_user_allocator_new_delete>::free
            (this->OrderPool,msg);
  return;
}

// Address: 0x80b6e7c
// Name: nsl::WorkThread::PushTransaction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:107
// Evidence: ev_94a0c6974ca4b4baeb7dbf6252cb6405f1d4689447001172507be6e7c4b7798e
/* DWARF original prototype: void PushTransaction(WorkThread * this, IMessageStruct * pMessage) */

void __thiscall nsl::WorkThread::PushTransaction(WorkThread *this,IMessageStruct *pMessage)

{
  uint uVar1;
  undefined4 uVar2;
  undefined4 uVar3;
  bool bVar4;
  TCPUser *this_00;
  TraceLog *pTVar5;
  
  pthread_mutex_lock((pthread_mutex_t *)&this->workerLock);
  if ((int)pMessage->mMsgType - 1U < 3) {
    std::
    queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
    ::push(&this->orderQueue,&pMessage);
  }
  else {
                    /* Unresolved local var: TCPUser * u@[???] */
    this_00 = Message::getUserFromMessage((Message *)pMessage);
    bVar4 = TCPUser::isAboutToDisconnect(this_00);
    if ((bVar4) || (bVar4 = TCPUser::isDisconnected(this_00), bVar4)) {
      bVar4 = true;
    }
    else {
      bVar4 = false;
    }
    if (bVar4) {
      TCPUser::SetWorking(this_00,false);
      Message::setUse((Message *)pMessage,false);
      pthread_cond_signal((pthread_cond_t *)&this->isEmpty);
      pthread_mutex_unlock((pthread_mutex_t *)&this->workerLock);
      pTVar5 = G_TraceLog();
      TraceLog::sysLog(pTVar5,8,"161don\'t put this user");
      return;
    }
    TCPUser::IncPendingWorkNum(this_00);
    TCPUser::SetWorking(this_00,true);
    std::
    queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
    ::push(&this->orderQueue,&pMessage);
    uVar3 = Message::ident._4_4_;
    uVar2 = (undefined4)Message::ident;
    uVar1 = this_00->mUserId;
    pTVar5 = G_TraceLog();
    TraceLog::sysLog(pTVar5,4,"RECV PUSH USER=%x, ID=%d, msg=%d",this_00,uVar1,uVar2,uVar3);
  }
  this->mQueueSize = this->mQueueSize + 1;
  pthread_cond_signal((pthread_cond_t *)&this->isEmpty);
  pthread_mutex_unlock((pthread_mutex_t *)&this->workerLock);
  return;
}

// Address: 0x80b7012
// Name: nsl::WorkThread::PopTransaction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:247
// Evidence: ev_d89b612ddcea0a527da6ec18776e07520c52a69c822ce26a32063e009ac6b1d0
/* DWARF original prototype: IMessageStruct * PopTransaction(WorkThread * this) */

IMessageStruct * __thiscall nsl::WorkThread::PopTransaction(WorkThread *this)

{
  Message *this_00;
  size_t sVar1;
  IMessageStruct **ppIVar2;
  TCPUser *this_01;
  
                    /* Unresolved local var: IMessageStruct * msg@[???] */
  pthread_mutex_lock((pthread_mutex_t *)&this->workerLock);
  while( true ) {
    sVar1 = std::
            queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
            ::size(&this->orderQueue);
    if (sVar1 != 0) break;
    pthread_cond_wait((pthread_cond_t *)&this->isEmpty,(pthread_mutex_t *)&this->workerLock);
  }
  ppIVar2 = std::
            queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
            ::front(&this->orderQueue);
  this_00 = (Message *)*ppIVar2;
  std::
  queue<nsl::IMessageStruct*,_std::deque<nsl::IMessageStruct*,_std::allocator<nsl::IMessageStruct*>_>_>
  ::pop(&this->orderQueue);
  if (2 < (int)(this_00->super_IMessageStruct).mMsgType - 1U) {
    this_01 = Message::getUserFromMessage(this_00);
    TCPUser::DecPendingWorkNum(this_01);
  }
  this->mQueueSize = this->mQueueSize - 1;
  pthread_mutex_unlock((pthread_mutex_t *)&this->workerLock);
  return &this_00->super_IMessageStruct;
}

// Address: 0x80b70ca
// Name: nsl::WorkThread::loop
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:368
// Evidence: ev_8685bab31ff80596333312d8eeb60626ac09775f37715cc4a77e66632ee4a6a2
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void loop(WorkThread * this, void * temp) */

void __thiscall nsl::WorkThread::loop(WorkThread *this,void *temp)

{
  char cVar1;
  int iVar2;
  undefined4 uVar3;
  undefined4 uVar4;
  bool bVar5;
  TraceLog *pTVar6;
  uint uVar7;
  TCPDispatcher *this_00;
  InterDispatcher *this_01;
  TimerThread *this_02;
  CMsgCell *this_03;
  CMsgCell *this_04;
  Message *this_05;
  CMsgCell *pCVar8;
  INTERNALMSG_HEADER *pIVar9;
  WorkThread *this_06;
  CommonDataPool *pCVar10;
  int iVar11;
  TCPUser *this_07;
  ActiveNetClose *this_08;
  ENUM_DATA_TYPE EVar12;
  LPPACKET_HEADER pPVar13;
  DWORD DVar14;
  int in_GS_OFFSET;
  TMsgCell<524288> TStack_80068;
  
                    /* Unresolved local var: IMessageStruct * recvMessage@[???]
                       Unresolved local var: ITimeEntity * teMsg@[???]
                       Unresolved local var: Message * pkMsg@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: TCPUser * pUser@[???]
                       Unresolved local var: CMsgCell * recvMsg@[???]
                       Unresolved local var: TCPDispatcher * handlerTCP@[???]
                       Unresolved local var: InterDispatcher * pInterHandler@[???]
                       Unresolved local var: TimerThread * timerThread@[???]
                       Unresolved local var: int DataType@[???]
                       Unresolved local var: int CompressLen@[???]
                       Unresolved local var: MSGCELL512K tmpBuffer@[???]
                       Unresolved local var: CMsgCell * encMsg@[???]
                       Unresolved local var: CMsgCell * zipMsg@[???] */
  pTVar6 = G_TraceLog();
  TraceLog::sysLog(pTVar6,8,"Start up WorkThread");
  uVar7 = GetThreadId(temp);
  *(uint *)(in_GS_OFFSET + -4) = uVar7;
  this_00 = Dispatchers::getTCPDispatcher(&pApp->super_Dispatchers);
  this_01 = Dispatchers::GetInterDispatcher(&pApp->super_Dispatchers);
  this_02 = Threads::getTimerThread(&pApp->super_Threads);
  TMsgCell<524288>::TMsgCell(&TStack_80068);
                    /* try { // try from 080b7158 to 080b7581 has its CatchHandler @ 080b75a8 */
  this_03 = GetMessageBuffer(0x80000);
  this_04 = GetMessageBuffer(0x80000);
  do {
    while( true ) {
      do {
                    /* Unresolved local var: int return_code@[???] */
        this_05 = (Message *)PopTransaction(this);
      } while (this_05 == (Message *)0x0);
      cVar1 = (this_05->super_IMessageStruct).mMsgType;
      if (cVar1 != '\x02') break;
      bVar5 = ITimeEntity::isTerminated((ITimeEntity *)this_05);
      if (bVar5) {
        pCVar10 = DataPools::getCommonDataPool(&pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        (*pCVar10->_vptr_CommonDataPool[2])(pCVar10,this_05);
      }
      else {
        iVar11 = (*(this_05->super_IMessageStruct)._vptr_IMessageStruct[2])(this_05);
        if (iVar11 != 0) {
          iVar2 = this_05->mOwnerWorkId;
          pTVar6 = G_TraceLog();
          TraceLog::sysLog(pTVar6,7,"Fail: TIME : failed to handle \'%d\', error_code(\'%d\').",
                           iVar2,iVar11);
        }
        if (((this_05->acUser != (TCPUser *)0x0) && (this_05->mBufferType != BUFFER_TYPE_NOT_SETTED)
            ) && (this_05->acUser = (TCPUser *)&this_05->acUser[-1].field_0xff,
                 this_05->acUser == (TCPUser *)0x0)) {
          *(undefined1 *)&this_05->mpSendBuffer = 0;
          TimerThread::PushTimeReqEvent(this_02,(ITimeEntity *)this_05);
        }
      }
LAB_080b758e:
      this->mTransactionCntPerSec = this->mTransactionCntPerSec + 1;
    }
    if (cVar1 == '\x03') goto LAB_080b758e;
    if (cVar1 == '\x01') {
                    /* Unresolved local var: INTERNALMSG_HEADER * pInterMsg@[???] */
      pCVar8 = Message::getCellFromMessage(this_05);
      pIVar9 = CMsgCell::GetInternalMsg(pCVar8);
      if (pIVar9->bWillDelete == true) {
        pIVar9->bWillDelete = false;
        pCVar10 = DataPools::getCommonDataPool(&pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        CommonDataPool::destroyMessage(pCVar10,this_05);
      }
      else {
        InterDispatcher::dispatch(this_01,this_05);
        pIVar9->bWillDelete = true;
        this_06 = Threads::getWorkThread(&pApp->super_Threads,pIVar9->mOwnerWorkId);
        PushTransaction(this_06,(IMessageStruct *)this_05);
      }
      goto LAB_080b758e;
    }
    this_07 = Message::getUserFromMessage(this_05);
    bVar5 = TCPUser::isAboutToDisconnect(this_07);
    if ((bVar5) || (bVar5 = TCPUser::isDisconnected(this_07), bVar5)) {
      bVar5 = true;
    }
    else {
      bVar5 = false;
    }
    if (!bVar5) {
      pCVar8 = Message::getCellFromMessage(this_05);
      EVar12 = TCPUser::getRecvDataType(this_07);
      pPVar13 = CMsgCell::GetPacket(pCVar8);
      DVar14 = PACKET_HEADER::getCategory(pPVar13);
      pTVar6 = G_TraceLog();
      TraceLog::sysLog(pTVar6,4,"RECV PCK ct    =%d",DVar14);
      pPVar13 = CMsgCell::GetPacket(pCVar8);
      DVar14 = PACKET_HEADER::getPacketID(pPVar13);
      pTVar6 = G_TraceLog();
      TraceLog::sysLog(pTVar6,4,"RECV PCK id    =%d",DVar14);
      pPVar13 = CMsgCell::GetPacket(pCVar8);
      uVar7 = pPVar13->sequence;
      pTVar6 = G_TraceLog();
      TraceLog::sysLog(pTVar6,4,"RECV PCK seq   =%u",uVar7);
      CMsgCell::GetPacket(pCVar8);
      if (EVar12 == RECV_DATA_NORMAL) {
        TCPDispatcher::dispatch(this_00,this_07,this_05);
        Message::setUse(this_05,false);
        uVar7 = TCPUser::GetPendingWorkNum(this_07);
        if (uVar7 == 0) {
          TCPUser::SetWorking(this_07,false);
        }
      }
      CMsgCell::Clear(this_04);
      CMsgCell::Clear(this_03);
      uVar4 = Message::ident._4_4_;
      uVar3 = (undefined4)Message::ident;
      pTVar6 = G_TraceLog();
      TraceLog::sysLog(pTVar6,8,"work ended id=%d",uVar3,uVar4);
      goto LAB_080b758e;
    }
    TCPUser::SetWorking(this_07,false);
    uVar4 = Message::ident._4_4_;
    uVar3 = (undefined4)Message::ident;
    pTVar6 = G_TraceLog();
    TraceLog::sysLog(pTVar6,7,&DAT_08161d20,uVar3,uVar4);
    Message::setUse(this_05,false);
    TCPUser::setActiveSyncByWorker(this_07,true);
    this_08 = G_ActiveNetClose();
    ActiveNetClose::pushActiveClose(this_08,this_07);
  } while( true );
}

// Address: 0x80b75c6
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:711
// Evidence: ev_c9be5b8733d4b102fa8bb3690aaeb5f9e23c9fd45fdafa1b7d9b82d1853d4362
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

// Address: 0x80b76c5
// Name: _GLOBAL__I__ZN3nsl11tlsThreadIdE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/WorkThread.cpp:711
// Evidence: ev_bf17aca60c4ef01b34c01d0d4d5ef730c55b2ab6e8cad0dd0ecccabbd285c92f
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl11tlsThreadIdE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

