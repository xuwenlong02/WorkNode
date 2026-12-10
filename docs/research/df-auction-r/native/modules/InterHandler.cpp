/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x807a9f0
// Name: InterHandler::initInterEvent
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/InterHandler.cpp:27
// Evidence: ev_e5c3785a41ace92d7131e9f10720f46b3dd74b89fd823be0387f1031837792a4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void initInterEvent(InterHandler * this) */

void __thiscall InterHandler::initInterEvent(InterHandler *this)

{
  TraceLog *pTVar1;
  CommonDataPool *pCVar2;
  NSLDBThread *pNVar3;
  int in_GS_OFFSET;
  tagAUCTION_DB_GET_REGISTED_ITEM local_118;
  tagAUCTION_DB_GET_AVERAGE_PRICE local_63;
  DBTR_HEADER local_39;
  Message *local_24;
  CMsgCell *local_20;
  Message *local_1c;
  CMsgCell *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,5,"In  initInterEvent");
                    /* Unresolved local var: DBTR_AUCTION_DB_GET_AVERAGE_PRICE
                       dbtr_get_average_price@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,&DAT_0815a1b8);
  tagAUCTION_DB_GET_AVERAGE_PRICE::tagAUCTION_DB_GET_AVERAGE_PRICE(&local_63);
  pCVar2 = nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_24 = nsl::CommonDataPool::createMessage(pCVar2,3);
  local_20 = nsl::Message::getCellFromMessage(local_24);
  nsl::CMsgCell::operator<<(local_20,&local_63.super_DBTR_HEADER);
  pNVar3 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(pNVar3,local_24);
                    /* Unresolved local var: DBTR_AUCTION_DB_GET_ROI_AVERAGE_PRICE_INFO
                       dbtr_get_roi_average_price@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,&DAT_0815a1f4);
  tagAUCTION_DB_GET_ROI_AVERAGE_PRICE_INFO::tagAUCTION_DB_GET_ROI_AVERAGE_PRICE_INFO
            ((tagAUCTION_DB_GET_ROI_AVERAGE_PRICE_INFO *)&local_39);
  pCVar2 = nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_1c = nsl::CommonDataPool::createMessage(pCVar2,3);
  local_18 = nsl::Message::getCellFromMessage(local_1c);
  nsl::CMsgCell::operator<<(local_18,&local_39);
  pNVar3 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(pNVar3,local_1c);
                    /* Unresolved local var: DBTR_AUCTION_DB_GET_REGISTED_ITEM
                       dbtr_get_auction_main@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,&DAT_0815a230);
  tagAUCTION_DB_GET_REGISTED_ITEM::tagAUCTION_DB_GET_REGISTED_ITEM(&local_118);
  pCVar2 = nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(pCVar2,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_118.super_DBTR_HEADER);
  pNVar3 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(pNVar3,local_14);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,5,"Out initInterEvent");
  return;
}

// Address: 0x807ac18
// Name: InterHandler::onINTER_SERVICE_UNAVAILABLE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/InterHandler.cpp:86
// Evidence: ev_b43d1aa4e21c129458e4ea8b52a3ddea3f96a0346ed02378fcaacfaee89aaf4c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onINTER_SERVICE_UNAVAILABLE(InterHandler * this, CMsgCell *
   pCell) */

DWORD __thiscall InterHandler::onINTER_SERVICE_UNAVAILABLE(InterHandler *this,CMsgCell *pCell)

{
  TE_Entity<HandlerFor_TE_> *pTVar1;
  bool bVar2;
  TraceLog *pTVar3;
  char *pcVar4;
  Zone *pZVar5;
  TCPUser *u;
  CommonDataPool *this_00;
  Auction *this_01;
  PAY_TYPE PVar6;
  GameDataPool *this_02;
  WorkThread *this_03;
  TimerThread *this_04;
  int in_GS_OFFSET;
  undefined1 local_68 [22];
  PACKET_HEADER local_52;
  INTERNALMSG_HEADER *local_40;
  GSArea *local_3c;
  ISession *local_38;
  TE_Entity<HandlerFor_TE_> *local_34;
  InternalMsg *local_30;
  TCPUser *local_2c;
  Message *local_28;
  CMsgCell *local_24;
  InternalMsg *local_20;
  
                    /* Unresolved local var: INTERNALMSG_SERVICE_UNAVAILABLE * pInterMsg@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Character * pCharacter@[???]
                       Unresolved local var: PCK_AUCTION_SERVICE_UNAVAILABLE_AG pck@[???]
                       Unresolved local var: PCK_AUCTION_SERVICE_UNAVAILABLE_PG pck_pg@[???]
                       Unresolved local var: MAP_OBJECTS_ITER iter@[???]
                       Unresolved local var: TE_Entity<HandlerFor_TE_> *
                       pTIME_AUCTION_TRY_SHUTDOWN@[???]
                       Unresolved local var: InternalMsg * pArg@[???] */
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"In  onINTER_SERVICE_UNAVAILABLE");
  local_40 = nsl::CMsgCell::GetInternalMsg(pCell);
  pcVar4 = nsl::GetErrorStr((int)local_40[1].pNextJob);
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"Reason %s",pcVar4);
  pZVar5 = G_Zone();
  local_3c = (GSArea *)pZVar5->mArea[0];
  GSArea::SetServiceRunning(local_3c,false);
  PCK_AUCTION_SERVICE_UNAVAILABLE_AG::PCK_AUCTION_SERVICE_UNAVAILABLE_AG
            ((PCK_AUCTION_SERVICE_UNAVAILABLE_AG *)&local_52);
  PCK_AUCTION_SERVICE_UNAVAILABLE_PG::PCK_AUCTION_SERVICE_UNAVAILABLE_PG
            ((PCK_AUCTION_SERVICE_UNAVAILABLE_PG *)(local_68 + 4));
  nsl::IArea::getBeginIter((IArea *)local_68);
  do {
    bVar2 = nsl::IArea::isIterEnd(&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_68._0_4_);
    if (bVar2) {
      this_02 = (GameDataPool *)
                nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_34 = GameDataPool::createTimeEntity(this_02);
      local_30 = nsl::ITimeEntity::getArg(&local_34->super_ITimeEntity);
      local_30->workIndex = 0;
      nsl::TE_Entity<HandlerFor_TE_>::regist
                (local_34,0x20,5000,0xffffffff,
                 (this->super_IInterHandler).super_IHandler.pTimeHandler,
                 (anon_struct_8_2_66589125)0x807a29a);
      pTVar1 = local_34;
      if ((local_34->super_ITimeEntity).check_period == 0) {
                    /* Unresolved local var: InternalMsg * pArg@[???] */
        local_20 = nsl::ITimeEntity::getArg(&local_34->super_ITimeEntity);
        pTVar1 = local_34;
        this_03 = nsl::Threads::getWorkThread(&nsl::pApp->super_Threads,local_20->workIndex);
        nsl::WorkThread::PushTransaction(this_03,(IMessageStruct *)pTVar1);
      }
      else {
        this_04 = nsl::Threads::getTimerThread(&nsl::pApp->super_Threads);
        nsl::TimerThread::PushTimeReqEvent(this_04,&pTVar1->super_ITimeEntity);
      }
      pTVar3 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar3,5,"Out  onINTER_SERVICE_UNAVAILABLE");
      return 0;
    }
                    /* Unresolved local var: TCPUser * pTcpUser@[???] */
    local_38 = nsl::IArea::getValueFromIter(&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_68._0_4_)
    ;
    local_2c = nsl::ISession::getTCPUser(local_38);
    bVar2 = nsl::TCPUser::isAboutToDisconnect(local_2c);
    if (bVar2) {
LAB_0807ad18:
      bVar2 = false;
    }
    else {
      bVar2 = nsl::TCPUser::isDisconnected(local_2c);
      if (bVar2) goto LAB_0807ad18;
      bVar2 = true;
    }
    if (bVar2) {
                    /* Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
      u = nsl::ISession::getTCPUser(local_38);
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_28 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_24 = nsl::Message::getCellFromMessage(local_28);
      this_01 = G_Auction();
      PVar6 = Auction::GetPayType(this_01);
      if (PVar6 == PAY_TYPE_POINT) {
        nsl::CMsgCell::operator<<(local_24,(LPPACKET_HEADER)(local_68 + 4));
      }
      else {
        nsl::CMsgCell::operator<<(local_24,&local_52);
      }
      nsl::CMsgCell::PAD(local_24);
      nsl::TCPSendThread::PushSendMsg((this->super_IInterHandler).super_IHandler.sendTCP_,local_28);
    }
    std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator++
              ((_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> *)local_68);
  } while( true );
}

// Address: 0x807af06
// Name: InterHandler::onINTER_DESTORY_CHARACTER
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/InterHandler.cpp:155
// Evidence: ev_23dc1da8bcb780b0308ab98fbe7e15e273223ccb27b098f2a4900dffddb06736
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onINTER_DESTORY_CHARACTER(InterHandler * this, CMsgCell * pCell)
    */

DWORD __thiscall InterHandler::onINTER_DESTORY_CHARACTER(InterHandler *this,CMsgCell *pCell)

{
  char cVar1;
  uint id;
  ConInterface *pConInterface;
  bool bVar2;
  TraceLog *pTVar3;
  INTERNALMSG_HEADER *pIVar4;
  Zone *pZVar5;
  GameDataPool *pGVar6;
  TCPUser *this_00;
  int in_GS_OFFSET;
  Character *local_28;
  
                    /* Unresolved local var: Character * pCharacter@[???]
                       Unresolved local var: bool bActiveClosing@[???]
                       Unresolved local var: int workIndex@[???]
                       Unresolved local var: uint characKey@[???]
                       Unresolved local var: int areaIndex@[???]
                       Unresolved local var: INTERNALMSG_DESTROY_CHARACTER * pInterMsg@[???]
                       Unresolved local var: TCPUser * pUser@[???] */
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"In  onINTER_DESTORY_CHARACTER");
  pIVar4 = nsl::CMsgCell::GetInternalMsg(pCell);
  cVar1 = *(char *)&pIVar4[1].pNextJob;
  id = pIVar4->characKey;
  if (pIVar4[1].workIndex == 0) {
    pZVar5 = G_Zone();
    local_28 = (Character *)nsl::IArea::getMemberAt(pZVar5->mArea[0],id);
    pZVar5 = G_Zone();
    (*pZVar5->mArea[0]->_vptr_IArea[4])(pZVar5->mArea[0],id);
  }
  else {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar3,7,"Fail: onINTER_DESTORY_CHARACTER : Error");
  }
  bVar2 = auction::Character::isActiveTCPUser(local_28);
  if (bVar2) {
    pConInterface = *(ConInterface **)((int)&pIVar4[1].pNextJob + 1);
    pGVar6 = (GameDataPool *)
             nsl::DataPools::getCommonDataPool
                       (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    GameDataPool::destroyConInfo(pGVar6,pConInterface);
  }
  this_00 = nsl::ISession::getTCPUser(&local_28->super_ISession);
  pGVar6 = (GameDataPool *)
           nsl::DataPools::getCommonDataPool
                     (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  GameDataPool::destroyCharacter(pGVar6,local_28);
  if (cVar1 == '\0') {
    puts("Passive Close Sync Ok");
    nsl::TCPUser::setPassiveSyncByWorker(this_00,true);
  }
  else {
    puts("Active Close Sync Ok");
    nsl::TCPUser::setActiveSyncByWorker(this_00,true);
  }
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"Out onINTER_DESTORY_CHARACTER");
  return 0;
}

// Address: 0x807b09b
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/InterHandler.cpp:220
// Evidence: ev_f880e5945c8ded554bfaaa4e7ef323bce743da4e4225e6aece00a302bffbdf81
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
  }
  return;
}

// Address: 0x807b1d7
// Name: _GLOBAL__I__ZN12InterHandler14initInterEventEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/InterHandler.cpp:220
// Evidence: ev_0cb92348fcbd26d8d380e454f05cce0ba3fa30f516544d71f4d362e4f40b614c
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN12InterHandler14initInterEventEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

