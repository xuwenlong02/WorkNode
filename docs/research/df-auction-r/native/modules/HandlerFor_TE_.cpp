/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8079be8
// Name: HandlerFor_TE_::initTimeEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:20
// Evidence: ev_4a26555d398f67b97c5d902855d22c526aa21ba64bad645482fd74569bbe81a6
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void initTimeEvent(HandlerFor_TE_ * this) */

void __thiscall HandlerFor_TE_::initTimeEvent(HandlerFor_TE_ *this)

{
  TraceLog *pTVar1;
  GameDataPool *pGVar2;
  TE_Entity<HandlerFor_TE_> *pTVar3;
  InternalMsg *pIVar4;
  WorkThread *pWVar5;
  TimerThread *pTVar6;
  int in_GS_OFFSET;
  
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,8,"In  initTimeEvent");
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> * ptime_expire_event@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pGVar2 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  pTVar3 = GameDataPool::createTimeEntity(pGVar2);
  pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
  pIVar4->workIndex = 0;
  nsl::TE_Entity<HandlerFor_TE_>::regist
            (pTVar3,0x19,2000,0xffffffff,(this->super_ITimeHandler).super_IHandler.pTimeHandler,
             (anon_struct_8_2_66589125)0x807a0e2);
  if ((pTVar3->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
    pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
    pWVar5 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar4->workIndex);
    nsl::WorkThread::PushTransaction(pWVar5,(IMessageStruct *)pTVar3);
  }
  else {
    pTVar6 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
    nsl::TimerThread::PushTimeReqEvent(pTVar6,&pTVar3->super_ITimeEntity);
  }
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> * ptime_stlog_event@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pGVar2 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  pTVar3 = GameDataPool::createTimeEntity(pGVar2);
  pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
  pIVar4->workIndex = 0;
  nsl::TE_Entity<HandlerFor_TE_>::regist
            (pTVar3,0x1c,10000,0xffffffff,(this->super_ITimeHandler).super_IHandler.pTimeHandler,
             (anon_struct_8_2_66589125)0x807a154);
  if ((pTVar3->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
    pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
    pWVar5 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar4->workIndex);
    nsl::WorkThread::PushTransaction(pWVar5,(IMessageStruct *)pTVar3);
  }
  else {
    pTVar6 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
    nsl::TimerThread::PushTimeReqEvent(pTVar6,&pTVar3->super_ITimeEntity);
  }
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> * ptime_cfg_event@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pGVar2 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  pTVar3 = GameDataPool::createTimeEntity(pGVar2);
  pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
  pIVar4->workIndex = 0;
  nsl::TE_Entity<HandlerFor_TE_>::regist
            (pTVar3,1,5000,0xffffffff,(this->super_ITimeHandler).super_IHandler.pTimeHandler,
             (anon_struct_8_2_66589125)0x807a4d4);
  if ((pTVar3->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
    pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
    pWVar5 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar4->workIndex);
    nsl::WorkThread::PushTransaction(pWVar5,(IMessageStruct *)pTVar3);
  }
  else {
    pTVar6 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
    nsl::TimerThread::PushTimeReqEvent(pTVar6,&pTVar3->super_ITimeEntity);
  }
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> * pTimeDbPing@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pGVar2 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  pTVar3 = GameDataPool::createTimeEntity(pGVar2);
  pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
  pIVar4->workIndex = 0;
  nsl::TE_Entity<HandlerFor_TE_>::regist
            (pTVar3,0x1d,10000,0xffffffff,(this->super_ITimeHandler).super_IHandler.pTimeHandler,
             (anon_struct_8_2_66589125)0x807a204);
  if ((pTVar3->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
    pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
    pWVar5 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar4->workIndex);
    nsl::WorkThread::PushTransaction(pWVar5,(IMessageStruct *)pTVar3);
  }
  else {
    pTVar6 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
    nsl::TimerThread::PushTimeReqEvent(pTVar6,&pTVar3->super_ITimeEntity);
  }
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> *
                       pTimeUpdateAveragePrice@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pGVar2 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  pTVar3 = GameDataPool::createTimeEntity(pGVar2);
  pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
  pIVar4->workIndex = 0;
  nsl::TE_Entity<HandlerFor_TE_>::regist
            (pTVar3,0x28,60000,0xffffffff,(this->super_ITimeHandler).super_IHandler.pTimeHandler,
             (anon_struct_8_2_66589125)0x807a568);
  if ((pTVar3->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
    pIVar4 = nsl::ITimeEntity::getArg(&pTVar3->super_ITimeEntity);
    pWVar5 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,pIVar4->workIndex);
    nsl::WorkThread::PushTransaction(pWVar5,(IMessageStruct *)pTVar3);
  }
  else {
    pTVar6 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
    nsl::TimerThread::PushTimeReqEvent(pTVar6,&pTVar3->super_ITimeEntity);
  }
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,8,"Out initTimeEvent");
  return;
}

// Address: 0x807a0e2
// Name: HandlerFor_TE_::onTIME_AUCTION_EXPIRE_EVENT_CHECK
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:156
// Evidence: ev_304834e8ee3eee9bcda82660f80c3b0d54186044c59646c3d53f922c000d18eb
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onTIME_AUCTION_EXPIRE_EVENT_CHECK(HandlerFor_TE_ * this,
   InternalMsg * pArg) */

DWORD __thiscall
HandlerFor_TE_::onTIME_AUCTION_EXPIRE_EVENT_CHECK(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  bool bVar1;
  TraceLog *pTVar2;
  Zone *pZVar3;
  Auction *this_00;
  
                    /* Unresolved local var: int return_code@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,8,"In  onTIME_AUCTION_EXPIRE_EVENT_CHECK");
  pZVar3 = G_Zone();
  bVar1 = GSArea::IsServiceRunning((GSArea *)pZVar3->mArea[0]);
  if (bVar1) {
    this_00 = G_Auction();
    Auction::ProcessMostRecentExpireItem(this_00);
  }
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,8,"Out  onTIME_AUCTION_EXPIRE_EVENT_CHECK");
  return 0;
}

// Address: 0x807a154
// Name: HandlerFor_TE_::onTIME_AUCTION_STATISTICS_COLLECTOR
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:173
// Evidence: ev_f5fba6132b7e5b7e10c3b59988172b4600ec86a7913b68ea9cc5a4171964e183
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onTIME_AUCTION_STATISTICS_COLLECTOR(HandlerFor_TE_ * this,
   InternalMsg * pArg) */

DWORD __thiscall
HandlerFor_TE_::onTIME_AUCTION_STATISTICS_COLLECTOR(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  TraceLog *pTVar1;
  StatisticsCollector *pSVar2;
  WorkThread *this_00;
  NSLDBThread *pNVar3;
  
                    /* Unresolved local var: int return_code@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,8,"In  onTIME_AUCTION_STATISTICS_COLLECTOR");
  pSVar2 = G_StatisticsCollector();
  StatisticsCollector::LoggingPerSec(pSVar2);
  pSVar2 = G_StatisticsCollector();
  StatisticsCollector::DataInitialization(pSVar2,false);
  this_00 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,0);
  nsl::WorkThread::InitTransactionCntPerSec(this_00);
  pNVar3 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  pNVar3->mTransactionCntPerSec = 0;
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,8,"Out  onTIME_AUCTION_STATISTICS_COLLECTOR");
  return 0;
}

// Address: 0x807a204
// Name: HandlerFor_TE_::onTIME_AUCTION_DB_PING
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:188
// Evidence: ev_04d99186ed31592524c3eb6c01978e85e86a99a101a54134fd30b88549f70a08
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onTIME_AUCTION_DB_PING(HandlerFor_TE_ * this, InternalMsg * pArg)
    */

DWORD __thiscall HandlerFor_TE_::onTIME_AUCTION_DB_PING(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  DBTR_HEADER local_2d;
  undefined4 local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: DBTR_AUCTION_DB_PING dbtrPing@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  local_18 = 0;
  tagAUCTION_DB_PING::tagAUCTION_DB_PING((tagAUCTION_DB_PING *)&local_2d);
  this_00 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_00,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_2d);
  this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(this_01,local_14);
  return 0;
}

// Address: 0x807a29a
// Name: HandlerFor_TE_::onTIME_AUCTION_TRY_SHUTDOWN
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:239
// Evidence: ev_38634aadfd5b4d41db41c00b9dbd3d45b1e63b1829e850eae4af1d7d738cde28
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Struct "LinuxService": ignoring overlapping field "isTerminated_" */
/* DWARF original prototype: DWORD onTIME_AUCTION_TRY_SHUTDOWN(HandlerFor_TE_ * this, InternalMsg *
   pArg) */

DWORD __thiscall HandlerFor_TE_::onTIME_AUCTION_TRY_SHUTDOWN(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  bool bVar1;
  TraceLog *pTVar2;
  WorkThread *this_00;
  size_t sVar3;
  int iVar4;
  NSLDBThread *pNVar5;
  Zone *pZVar6;
  LinuxService *pLVar7;
  TCPUser *u;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  undefined1 local_44 [24];
  size_t local_2c;
  MAP_OBJECTS_ITER local_28;
  int local_24;
  IArea *local_20;
  ISession *local_1c;
  int local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: int pendingWorkNumSum@[???]
                       Unresolved local var: int pendingDbNum@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Character * pCharacter@[???]
                       Unresolved local var: PCK_AUCTION_SERVICE_UNAVAILABLE_AG pck@[???]
                       Unresolved local var: MAP_OBJECTS_ITER iter@[???] */
  local_2c = 0;
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,7,"In  onTIME_AUCTION_TRY_SHUTDOWN");
  local_28._M_node = (_Base_ptr)0x0;
                    /* Unresolved local var: int i@[???] */
  local_18 = 0;
  while( true ) {
    iVar4 = nsl::Threads::getWorkThreadNum(&nsl::pApp->super_Threads);
    if (iVar4 <= local_18) break;
    this_00 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,local_18);
    sVar3 = nsl::WorkThread::GetQueueSizeNoLock(this_00);
    local_28._M_node = (_Base_ptr)((int)&(local_28._M_node)->_M_color + sVar3);
    local_18 = local_18 + 1;
  }
  local_24 = 0;
  pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  local_24 = pNVar5->mQueueSize;
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"work queue size: %d, db queue size: %d",local_28._M_node,local_24)
  ;
  pZVar6 = G_Zone();
  local_20 = pZVar6->mArea[0];
  if ((local_28._M_node == (_Base_ptr)0x0) && (local_24 == 0)) {
    nsl::TSystem<nsl::LinuxSystem>::sleep(1000);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar2,5,"These two should be 0, work queue size: %d, db queue size: %d",
               local_28._M_node,local_24);
    pLVar7 = nsl::LinuxService::getInstance();
    (*(pLVar7->super_IPlatform)._vptr_IPlatform[8])(pLVar7);
  }
  else {
    PCK_AUCTION_SERVICE_UNAVAILABLE_AG::PCK_AUCTION_SERVICE_UNAVAILABLE_AG
              ((PCK_AUCTION_SERVICE_UNAVAILABLE_AG *)(local_44 + 6));
    nsl::IArea::getBeginIter((IArea *)local_44);
    while( true ) {
      bVar1 = nsl::IArea::isIterEnd(local_20,(MAP_OBJECTS_ITER)local_44._0_4_);
      if (bVar1) break;
                    /* Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
      local_1c = nsl::IArea::getValueFromIter(local_20,(MAP_OBJECTS_ITER)local_44._0_4_);
      u = nsl::ISession::getTCPUser(local_1c);
      this_01 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_14 = nsl::CommonDataPool::getSendMessage(this_01,u);
      local_10 = nsl::Message::getCellFromMessage(local_14);
      nsl::CMsgCell::operator<<(local_10,(LPPACKET_HEADER)(local_44 + 6));
      nsl::CMsgCell::PAD(local_10);
      nsl::TCPSendThread::PushSendMsg((this->super_ITimeHandler).super_IHandler.sendTCP_,local_14);
      std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator++
                ((_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> *)local_44);
    }
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onTIME_AUCTION_TRY_SHUTDOWN");
  }
  return 0;
}

// Address: 0x807a4d4
// Name: HandlerFor_TE_::onTIME_CHECK_CONFIG
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:303
// Evidence: ev_01d18bc9f2fa6515bc645f6b0fad95bbd9e974561a0e82e8732f6ec96fd6b08b
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onTIME_CHECK_CONFIG(HandlerFor_TE_ * this, InternalMsg * pArg) */

DWORD __thiscall HandlerFor_TE_::onTIME_CHECK_CONFIG(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  TraceLog *pTVar1;
  DWORD DVar2;
  stat local_68;
  int local_10;
  
                    /* Unresolved local var: stat st@[???]
                       Unresolved local var: int rst@[???] */
  local_10 = stat(nsl::configpath,&local_68);
  if (local_10 < 0) {
    pTVar1 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar1,7,"onTIME_CHECK_CONFIG stat() : path[%s]",nsl::configpath);
    DVar2 = 1;
  }
  else {
    if (local_68.st_mtim.tv_sec != onTIME_CHECK_CONFIG::lexical_block_0::old_time) {
      nsl::is_config_changed = true;
    }
    if (nsl::is_config_reloaded != false) {
      pTVar1 = nsl::G_TraceLog();
      nsl::TraceLog::setMask(pTVar1);
      nsl::is_config_reloaded = false;
    }
    onTIME_CHECK_CONFIG::lexical_block_0::old_time = local_68.st_mtim.tv_sec;
    DVar2 = 0;
  }
  return DVar2;
}

// Address: 0x807a568
// Name: HandlerFor_TE_::onTIME_AUCTION_UPDATE_AVERAGE_PRICE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:331
// Evidence: ev_0cd11344c89d1c4208af77c9d3a2d3d849d9dc47534c1476ee6396b59ed9e450
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onTIME_AUCTION_UPDATE_AVERAGE_PRICE(HandlerFor_TE_ * this,
   InternalMsg * pArg) */

DWORD __thiscall
HandlerFor_TE_::onTIME_AUCTION_UPDATE_AVERAGE_PRICE(HandlerFor_TE_ *this,InternalMsg *pArg)

{
  bool bVar1;
  TraceLog *pTVar2;
  Zone *pZVar3;
  Auction *this_00;
  time_t local_14;
  tm *local_10;
  
                    /* Unresolved local var: time_t current_time@[???]
                       Unresolved local var: tm * now_tm@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,8,"In  onTIME_AUCTION_UPDATE_AVERAGE_PRICE");
  time(&local_14);
  local_10 = localtime(&local_14);
  pZVar3 = G_Zone();
  bVar1 = GSArea::IsServiceRunning((GSArea *)pZVar3->mArea[0]);
  if (((bVar1) && ((this->mOldTM).tm_mday != local_10->tm_mday)) && (local_10->tm_hour == 6)) {
    this_00 = G_Auction();
    Auction::UpdateAveragePrice(this_00);
    (this->mOldTM).tm_sec = local_10->tm_sec;
    (this->mOldTM).tm_min = local_10->tm_min;
    (this->mOldTM).tm_hour = local_10->tm_hour;
    (this->mOldTM).tm_mday = local_10->tm_mday;
    (this->mOldTM).tm_mon = local_10->tm_mon;
    (this->mOldTM).tm_year = local_10->tm_year;
    (this->mOldTM).tm_wday = local_10->tm_wday;
    (this->mOldTM).tm_yday = local_10->tm_yday;
    (this->mOldTM).tm_isdst = local_10->tm_isdst;
    (this->mOldTM).tm_gmtoff = local_10->tm_gmtoff;
    (this->mOldTM).tm_zone = local_10->tm_zone;
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"UPDATE AVERAGE PRICE");
  }
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,8,"Out  onTIME_AUCTION_UPDATE_AVERAGE_PRICE");
  return 0;
}

// Address: 0x807a66b
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:380
// Evidence: ev_62e3f7922885494666bcce4cfb7d668eaaadf9ca87745fecefadef75ca967c71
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
    if (nsl::GlobalInstance<Zone>::sync == '\0') {
      nsl::GlobalInstance<Zone>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Zone>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Zone>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<StatisticsCollector>::sync == '\0') {
      nsl::GlobalInstance<StatisticsCollector>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<StatisticsCollector>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<StatisticsCollector>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x807a7e4
// Name: _GLOBAL__I__ZN14HandlerFor_TE_13initTimeEventEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_TE_.cpp:380
// Evidence: ev_dc181896ef193057cb2b8991077285c4dbb418c40f42bfcfe5a49b32b1ff94c9
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN14HandlerFor_TE_13initTimeEventEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

