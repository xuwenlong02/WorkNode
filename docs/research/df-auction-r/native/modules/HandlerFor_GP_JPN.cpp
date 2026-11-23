/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8077498
// Name: HandlerFor_GP_::onAUCTION_REGIST_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:69
// Evidence: ev_3910c28552454c2bde12f98b6b1edc8dcab5c87d9c026fb9a55a40b00a1e271a
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_REGIST_GP(HandlerFor_GP_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_REGIST_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  DWORD DVar3;
  GameDataPool *this_00;
  Zone *pZVar4;
  uint characKey;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  PACKET_HEADER local_32;
  LPPACKET_HEADER local_20;
  Character *local_1c;
  GSArea *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: LPPCK_AUCTION_REGIST_GP pPck@[???]
                       Unresolved local var: Character * pCharacter@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_ACK_PG ackPck@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_REGIST_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    local_20 = nsl::CMsgCell::GetPacket(pCell);
    this_00 = (GameDataPool *)
              nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_1c = GameDataPool::createCharacter(this_00);
    auction::Character::setPassiveTCPUser(local_1c,u);
    PCK_AUCTION_REGIST_ACK_PG::PCK_AUCTION_REGIST_ACK_PG((PCK_AUCTION_REGIST_ACK_PG *)&local_32);
    pZVar4 = G_Zone();
    local_18 = (GSArea *)pZVar4->mArea[0];
    bVar1 = auction::Character::setArea(local_1c,0);
    if (bVar1) {
      local_32.ack = 0;
      bVar1 = GSArea::IsServiceRunning(local_18);
      if (!bVar1) {
        local_32.ack = 0x35;
      }
    }
    else {
      characKey = GSArea::GetSpareKey(local_18);
      auction::Character::setCharacKey(local_1c,characKey);
      auction::Character::setArea(local_1c,0);
      local_32.ack = 0x36;
    }
    this_01 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_14 = nsl::CommonDataPool::getSendMessage(this_01,u);
    local_10 = nsl::Message::getCellFromMessage(local_14);
    nsl::CMsgCell::operator<<(local_10,&local_32);
    nsl::CMsgCell::PAD(local_10);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_14);
    nsl::TCPUser::setBindedSession(u,true);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out  onAUCTION_REGIST_GP");
    DVar3 = 0;
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_REGIST_GP:this is not point server");
    DVar3 = 1;
  }
  return DVar3;
}

// Address: 0x8077664
// Name: HandlerFor_GP_::onAUCTION_ASK_AVERAGE_PRICE_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:136
// Evidence: ev_83dea6cb08587db619b8ff5f9937472bbb462b3ad20e85f1d05958d1b6985eac
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_ASK_AVERAGE_PRICE_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_ASK_AVERAGE_PRICE_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  uchar itemUpgradeValue;
  ulong itemId;
  bool bVar1;
  TraceLog *pTVar2;
  DWORD DVar3;
  Auction *this_00;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  ROI_AverageKey local_6c;
  PCK_AUCTION_ASK_AVERAGE_PRICE_PG local_52;
  int local_34;
  LPPACKET_HEADER local_30;
  undefined1 local_29;
  undefined4 local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_ASK_AVERAGE_PRICE_PG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_ASK_AVERAGE_PRICE_GP pPck@[???]
                       Unresolved local var: ROI_AverageKey roiAverageKey@[???]
                       Unresolved local var: char itemRefineValue@[???]
                       Unresolved local var: int AvePrice@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_34 = 0;
  PCK_AUCTION_ASK_AVERAGE_PRICE_PG::PCK_AUCTION_ASK_AVERAGE_PRICE_PG(&local_52);
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_ASK_AVERAGE_PRICE_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    local_30 = nsl::CMsgCell::GetPacket(pCell);
    ROI_AverageKey::ROI_AverageKey(&local_6c);
    local_29 = 0;
    local_28 = 0;
    itemUpgradeValue = *(uchar *)((int)&local_30[1].sequence + 2);
    itemId = *(ulong *)((int)&local_30[1].check_sum + 2);
    this_00 = G_Auction();
    local_34 = Auction::GetAveragePrice
                         (this_00,itemId,itemUpgradeValue,&local_6c,'\0',&local_52.average_price);
    if (local_52.average_price < 0) {
      local_52.average_price = 0;
    }
    local_52.char_idx = *(int *)(local_30 + 1);
    local_52.character_id = *(int *)((int)&local_30[1].sLength + 2);
    this_01 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::getSendMessage(this_01,u);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_52.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_20);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_ASK_AVERAGE_PRICE_GP");
    DVar3 = 0;
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_ASK_AVERAGE_PRICE_GP:this is not point server");
    DVar3 = 1;
  }
  return DVar3;
}

// Address: 0x80777f6
// Name: HandlerFor_GP_::onAUCTION_ASK_REGISTED_ITEM_NUM_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:188
// Evidence: ev_85765e757676ab5a44ac0cfb36a0bb2dd9d89ae2772ccefe20e47eaaf5d0cebb
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_ASK_REGISTED_ITEM_NUM_GP(HandlerFor_GP_ * this,
   CMsgCell * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_ASK_REGISTED_ITEM_NUM_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  bool bVar1;
  TraceLog *pTVar2;
  DWORD DVar3;
  Script *this_00;
  int iVar4;
  NSLDBThread *pNVar5;
  Auction *pAVar6;
  STItemInfo *pSVar7;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  PCK_AUCTION_ASK_REGISTED_ITEM_NUM_PG local_4b;
  undefined4 local_1c;
  LPPACKET_HEADER local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_ASK_REGISTED_ITEM_NUM_PG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_ASK_REGISTED_ITEM_NUM_GP pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_1c = 0;
  PCK_AUCTION_ASK_REGISTED_ITEM_NUM_PG::PCK_AUCTION_ASK_REGISTED_ITEM_NUM_PG(&local_4b);
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_ASK_REGISTED_ITEM_NUM_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    local_18 = nsl::CMsgCell::GetPacket(pCell);
    this_00 = nsl::G_Script();
    iVar4 = nsl::Script::findIntValue(this_00,1,0xd);
    pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    if (pNVar5->mQueueSize < iVar4) {
      iVar4 = *(int *)((int)&local_18[1].sLength + 2);
      pAVar6 = G_Auction();
      iVar4 = Auction::GetNowRegistedItemNum(pAVar6,iVar4);
      local_4b.now_registed_num = (short)iVar4;
    }
    else {
      local_4b.now_registed_num = -1;
    }
    itemId = *(ulong *)((int)&local_18[1].sequence + 1);
    pAVar6 = G_Auction();
    pSVar7 = Auction::GetItemInfo(pAVar6,itemId);
    if (pSVar7 == (STItemInfo *)0x0) {
      local_4b.now_registed_num = -2;
    }
    local_4b.char_idx = *(int *)(local_18 + 1);
    local_4b.character_id = *(int *)((int)&local_18[1].sLength + 2);
    local_4b.inven_type = *(uchar *)((int)&local_18[1].check_sum + 2);
    local_4b.slot_no = *(ushort *)((int)&local_18[1].check_sum + 3);
    local_4b.item_id = *(ulong *)((int)&local_18[1].sequence + 1);
    local_4b.add_info = *(int *)((int)&local_18[1].ack + 1);
    local_4b.price = *(int *)&local_18[2].msg_no;
    local_4b.instant_price = *(int *)((int)&local_18[2].sLength + 3);
    this_01 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_14 = nsl::CommonDataPool::getSendMessage(this_01,u);
    local_10 = nsl::Message::getCellFromMessage(local_14);
    nsl::CMsgCell::operator<<(local_10,&local_4b.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_10);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_14);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_ASK_REGISTED_ITEM_NUM_GP");
    DVar3 = 0;
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar2,7,"Out  onAUCTION_ASK_REGISTED_ITEM_NUM_GP:this is not point server");
    DVar3 = 1;
  }
  return DVar3;
}

// Address: 0x80779e2
// Name: HandlerFor_GP_::onAUCTION_REGIST_ITEM_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:248
// Evidence: ev_518a627161145d5baedcc4c82684d0ed8d59942d631610610b166c50eff87e59
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_REGIST_ITEM_GP(HandlerFor_GP_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_REGIST_ITEM_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  char userType;
  undefined4 uVar1;
  uint black_point;
  int instantPrice;
  int price;
  int ownerId;
  ulong itemId;
  LPPACKET_HEADER pPVar2;
  LPPACKET_HEADER pPVar3;
  LPPACKET_HEADER pPVar4;
  undefined4 uVar5;
  bool bVar6;
  TraceLog *pTVar7;
  DWORD DVar8;
  StatisticsCollector *pSVar9;
  Auction *pAVar10;
  int iVar11;
  CommonDataPool *pCVar12;
  char *pcVar13;
  int in_GS_OFFSET;
  PCK_AUCTION_LOG_MESSAGE_PG local_8e;
  PCK_AUCTION_REGIST_RESULT_PG local_58;
  DWORD local_3c;
  LPPACKET_HEADER local_38;
  STItemInfo *local_34;
  uint local_30;
  Message *local_2c;
  CMsgCell *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: LPPCK_AUCTION_REGIST_ITEM_GP pPck@[???]
                       Unresolved local var: PCK_AUCTION_LOG_MESSAGE_PG log_packet@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_RESULT_PG result_packet@[???] */
  local_3c = 0;
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar7,5,"In  onAUCTION_REGIST_ITEM_GP");
  bVar6 = IsPointServer(this);
  if (bVar6) {
    pSVar9 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar9,0);
    local_38 = nsl::CMsgCell::GetPacket(pCell);
    PrintDnfItemInfo((DnfItemInfo *)((int)&local_38[2].sequence + 2),this->mpSzBuffer);
    uVar1 = *(undefined4 *)((int)&local_38[1].sLength + 2);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,5,"onAUCTION_REGIST_ITEM_GP(), before RegistItem(), o_id : %d , item : %s",
               uVar1,this->mpSzBuffer);
    PCK_AUCTION_LOG_MESSAGE_PG::PCK_AUCTION_LOG_MESSAGE_PG(&local_8e);
    local_8e.char_idx = *(int *)(local_38 + 1);
    local_8e.auction_id._0_4_ = 0;
    local_8e.auction_id._4_4_ = 0;
    local_8e.auction_log_type = '\0';
    local_8e.character_id = *(int *)((int)&local_38[1].sLength + 2);
    local_8e.price = *(int *)((int)&local_38[2].sLength + 2);
    local_8e.item_id = *(ulong *)((int)&local_38[2].sequence + 3);
    local_8e.uniItemAttr = *(uchar *)((int)&local_38[2].ack + 3);
    local_8e.add_info = *(int *)(local_38 + 3);
    local_8e.endurance = *(ushort *)((int)&local_38[3].sLength + 2);
    local_8e.extendInfo = local_38[3].check_sum;
    pPVar2 = local_38 + 9;
    pPVar3 = local_38 + 8;
    iVar11 = *(int *)((int)&local_38[8].sLength + 3);
    black_point = *(uint *)((int)&local_38[7].check_sum + 3);
    instantPrice = *(int *)((int)&local_38[2].check_sum + 2);
    price = *(int *)((int)&local_38[2].sLength + 2);
    userType = *(char *)((int)&local_38[2].sLength + 1);
    pPVar4 = local_38 + 1;
    ownerId = *(int *)((int)&local_38[1].sLength + 2);
    pAVar10 = G_Auction();
    local_3c = Auction::RegistItem(pAVar10,ownerId,(char *)((int)&pPVar4->check_sum + 2),userType,
                                   price,instantPrice,black_point,iVar11,
                                   (ROI_Category *)((int)&pPVar3->check_sum + 3),
                                   (char *)((int)&pPVar2->sLength + 1),
                                   *(DnfItemInfo *)((int)&local_38[2].sequence + 2),
                                   &local_8e.auction_id,0,-1,(char *)0x0,false);
    PCK_AUCTION_REGIST_RESULT_PG::PCK_AUCTION_REGIST_RESULT_PG(&local_58);
    local_58.char_idx = *(int *)(local_38 + 1);
    local_58.owner_id = *(int *)((int)&local_38[1].sLength + 2);
    if (local_3c == 0) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
      local_58.regist_result = '\x01';
      itemId = *(ulong *)((int)&local_38[2].sequence + 3);
      pAVar10 = G_Auction();
      local_34 = Auction::GetItemInfo(pAVar10,itemId);
      if (local_34 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
        local_30 = (uint)local_34->category_;
        pAVar10 = G_Auction();
        bVar6 = Auction::IsAvatarCategory(pAVar10,local_30);
        if (bVar6) {
          pPVar2 = local_38 + 5;
          iVar11 = *(int *)(local_38 + 3);
          pAVar10 = G_Auction();
          Auction::AddAvatarEmblemInfo
                    (pAVar10,iVar11,(stAvatarEmblemInfo_t *)((int)&pPVar2->sequence + 1));
        }
      }
    }
    else {
      local_58.regist_result = '\0';
      local_8e.auction_log_type = '\x01';
      pSVar9 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar9,0,local_3c);
      pAVar10 = G_Auction();
      iVar11 = Auction::TransErrToReason(pAVar10,local_3c);
      local_58.result_because = (uchar)iVar11;
    }
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_2c = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_28 = nsl::Message::getCellFromMessage(local_2c);
    nsl::CMsgCell::operator<<(local_28,&local_8e.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_28);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_2c);
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_58.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_20);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
    uVar5 = local_8e.auction_id._4_4_;
    uVar1 = (undefined4)local_8e.auction_id;
    if (local_3c == 0) {
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar7,5,"Out onAUCTION_REGIST_ITEM_GP, auction_id : %llu",uVar1,uVar5);
    }
    else {
      if (local_3c == 9) {
        pcVar13 = nsl::GetErrorStr(9);
        uVar5 = local_8e.auction_id._4_4_;
        uVar1 = (undefined4)local_8e.auction_id;
        pTVar7 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar7,7,"Out onAUCTION_REGIST_ITEM_GP , auction_id : %llu, %s",uVar1,uVar5,
                   pcVar13);
        return local_3c;
      }
      pcVar13 = nsl::GetErrorStr(local_3c);
      uVar5 = local_8e.auction_id._4_4_;
      uVar1 = (undefined4)local_8e.auction_id;
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar7,5,"Out onAUCTION_REGIST_ITEM_GP , auction_id : %llu, %s",uVar1,uVar5,pcVar13
                );
    }
    DVar8 = 0;
  }
  else {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"Out  onAUCTION_REGIST_ITEM_GP:this is not point server");
    DVar8 = 1;
  }
  return DVar8;
}

// Address: 0x8077ef2
// Name: HandlerFor_GP_::onAUCTION_REGIST_CANCEL_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:380
// Evidence: ev_559d3987d0176aed7cb832e585101ca3bec833295c477fcdd0f91f586b5f7d89
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_REGIST_CANCEL_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_REGIST_CANCEL_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  undefined4 uVar1;
  undefined4 uVar2;
  undefined4 uVar3;
  __int64 auctionId;
  bool bVar4;
  TraceLog *pTVar5;
  DWORD DVar6;
  StatisticsCollector *pSVar7;
  Auction *pAVar8;
  int iVar9;
  CommonDataPool *this_00;
  char *pcVar10;
  int in_GS_OFFSET;
  PCK_AUCTION_REGIST_CANCEL_RESULT_PG local_48;
  int local_2c;
  LPPACKET_HEADER local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: LPPCK_AUCTION_REGIST_CANCEL_GP pPck@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_CANCEL_RESULT_PG
                       cancel_result_packet@[???] */
  local_2c = 0;
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar5,5,"In  onAUCTION_REGIST_CANCEL_GP");
  bVar4 = IsPointServer(this);
  if (bVar4) {
    pSVar7 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar7,1);
    local_28 = nsl::CMsgCell::GetPacket(pCell);
    uVar1 = *(undefined4 *)((int)&local_28[1].check_sum + 2);
    uVar2 = *(undefined4 *)((int)&local_28[1].sequence + 2);
    uVar3 = *(undefined4 *)((int)&local_28[1].sLength + 2);
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar5,5,
               "onAUCTION_REGIST_CANCEL_GP(), before RegistCancel(), o_id : %d, au_id : %llu",uVar3,
               uVar1,uVar2);
    PCK_AUCTION_REGIST_CANCEL_RESULT_PG::PCK_AUCTION_REGIST_CANCEL_RESULT_PG(&local_48);
    local_48.char_idx = *(int *)(local_28 + 1);
    local_48.owner_id = *(int *)((int)&local_28[1].sLength + 2);
    auctionId = *(__int64 *)((int)&local_28[1].check_sum + 2);
    iVar9 = *(int *)((int)&local_28[1].sLength + 2);
    pAVar8 = G_Auction();
    local_2c = Auction::RegistCancel(pAVar8,iVar9,auctionId);
    if (local_2c == 0) {
      local_48.cancel_result = '\x01';
    }
    else {
      local_48.cancel_result = '\0';
      pSVar7 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar7,1,local_2c);
      pAVar8 = G_Auction();
      iVar9 = Auction::TransErrToReason(pAVar8,local_2c);
      local_48.result_because = (uchar)iVar9;
    }
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    this_00 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::getSendMessage(this_00,u);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_48.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_20);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
    if (local_2c == 0) {
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_REGIST_CANCEL_GP");
    }
    else {
      pcVar10 = nsl::GetErrorStr(local_2c);
      uVar1 = *(undefined4 *)((int)&local_28[1].check_sum + 2);
      uVar2 = *(undefined4 *)((int)&local_28[1].sequence + 2);
      uVar3 = *(undefined4 *)((int)&local_28[1].sLength + 2);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,5,"Out onAUCTION_REGIST_CANCEL_GP, owner:%d, auId:%llu, %s",uVar3,uVar1,
                 uVar2,pcVar10);
    }
    DVar6 = 0;
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"Out  onAUCTION_REGIST_CANCEL_GP:this is not point server");
    DVar6 = 1;
  }
  return DVar6;
}

// Address: 0x807812e
// Name: HandlerFor_GP_::onAUCTION_BIDDING_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:460
// Evidence: ev_4c3cf58e9d38400c8b9dbe59dfc7cad0f8f7b89da2cdc2a09f9bc09162b4e077
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_BIDDING_GP(HandlerFor_GP_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_BIDDING_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  undefined4 uVar1;
  undefined4 uVar2;
  undefined4 uVar3;
  undefined4 uVar4;
  int buyerId;
  __int64 auctionId;
  LPPACKET_HEADER pPVar5;
  bool bVar6;
  TraceLog *pTVar7;
  DWORD DVar8;
  StatisticsCollector *pSVar9;
  Script *this_00;
  int iVar10;
  NSLDBThread *pNVar11;
  char *pcVar12;
  Auction *pAVar13;
  CommonDataPool *pCVar14;
  int in_GS_OFFSET;
  PCK_AUCTION_BIDDING_RESULT_PG local_b6;
  PCK_AUCTION_LOG_MESSAGE_PG local_6a;
  int local_34;
  LPPACKET_HEADER local_30;
  Message *local_2c;
  CMsgCell *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_BIDDING_RESULT_PG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_BIDDING_GP pPck@[???]
                       Unresolved local var: PCK_AUCTION_LOG_MESSAGE_PG log_packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_34 = 0;
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar7,5,"In  onAUCTION_BIDDING_GP");
  bVar6 = IsPointServer(this);
  if (bVar6) {
    pSVar9 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar9,2);
    PCK_AUCTION_BIDDING_RESULT_PG::PCK_AUCTION_BIDDING_RESULT_PG(&local_b6);
    local_30 = nsl::CMsgCell::GetPacket(pCell);
    uVar1 = *(undefined4 *)((int)&local_30[2].check_sum + 1);
    uVar2 = *(undefined4 *)((int)&local_30[2].sequence + 1);
    uVar3 = *(undefined4 *)((int)&local_30[2].sLength + 1);
    uVar4 = *(undefined4 *)((int)&local_30[1].sLength + 2);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,5,
               "onAUCTION_BIDDING_GP(), before Bidding(), b_id : %d , price : %d, au_id : %llu",
               uVar4,uVar3,uVar1,uVar2);
    PCK_AUCTION_LOG_MESSAGE_PG::PCK_AUCTION_LOG_MESSAGE_PG(&local_6a);
    local_6a.char_idx = *(int *)(local_30 + 1);
    local_6a.auction_log_type = '\x02';
    local_6a.character_id = *(int *)((int)&local_30[1].sLength + 2);
    local_6a.price = *(int *)((int)&local_30[2].sLength + 1);
    local_6a.auction_id._4_4_ = *(undefined4 *)((int)&local_30[2].sequence + 1);
    local_6a.auction_id._0_4_ = *(undefined4 *)((int)&local_30[2].check_sum + 1);
    this_00 = nsl::G_Script();
    iVar10 = nsl::Script::findIntValue(this_00,1,0xd);
    pNVar11 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    if (pNVar11->mQueueSize < iVar10) {
      iVar10 = *(int *)((int)&local_30[2].sLength + 1);
      auctionId = *(__int64 *)((int)&local_30[2].check_sum + 1);
      pPVar5 = local_30 + 1;
      buyerId = *(int *)((int)&local_30[1].sLength + 2);
      pAVar13 = G_Auction();
      local_34 = Auction::Bidding(pAVar13,buyerId,(char *)((int)&pPVar5->check_sum + 2),auctionId,
                                  iVar10,local_b6.owner_nexon_id,&local_b6.charge_point);
    }
    else {
      local_34 = 0x31;
    }
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"onAUCTION_BIDDING_GP return code : %d",local_34);
    if (local_34 == 0) {
      local_b6.bidding_result = '\x01';
    }
    else {
      local_b6.bidding_result = '\0';
      local_6a.auction_log_type = '\x03';
      pcVar12 = nsl::GetErrorStr(local_34);
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar7,5,"onAUCTION_BIDDING_GP, G_Auction()->Bidding() %s",pcVar12);
      pSVar9 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar9,2,local_34);
      pAVar13 = G_Auction();
      iVar10 = Auction::TransErrToReason(pAVar13,local_34);
      local_b6.result_because = (uchar)iVar10;
    }
    local_b6.char_idx = *(int *)(local_30 + 1);
    local_b6.buyer_id = *(int *)((int)&local_30[1].sLength + 2);
    local_b6.auction_id._4_4_ = *(undefined4 *)((int)&local_30[2].sequence + 1);
    local_b6.auction_id._0_4_ = *(undefined4 *)((int)&local_30[2].check_sum + 1);
    local_b6.price = *(int *)((int)&local_30[2].sLength + 1);
                    /* Unresolved local var: Message * newMsg@[???]
                       Unresolved local var: CMsgCell * newCell@[???] */
    pCVar14 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::getSendMessage(pCVar14,u);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_6a.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_20);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
    pCVar14 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_2c = nsl::CommonDataPool::getSendMessage(pCVar14,u);
    local_28 = nsl::Message::getCellFromMessage(local_2c);
    nsl::CMsgCell::operator<<(local_28,&local_b6.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_28);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_2c);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,5,"Out onAUCTION_BIDDING_GP");
    DVar8 = 0;
  }
  else {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"Out  onAUCTION_BIDDING_GP:this is not point server");
    DVar8 = 1;
  }
  return DVar8;
}

// Address: 0x80784f8
// Name: HandlerFor_GP_::onAUCTION_SEARCH_BY_ITEMKEY_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:952
// Evidence: ev_129739ffcfe97d374a44fdc7d72f2fcc2476fe35c626bb7d27fbf7c35d83bebe
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_SEARCH_BY_ITEMKEY_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_SEARCH_BY_ITEMKEY_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  int uiId;
  LPPACKET_HEADER pPVar1;
  LPPACKET_HEADER pPVar2;
  AuctionItemInfo *pAVar3;
  bool bVar4;
  TraceLog *pTVar5;
  Auction *pAVar6;
  PAY_TYPE PVar7;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_ITEM_LIST_PG local_2065;
  DWORD local_28;
  LPPACKET_HEADER local_24;
  Message *local_20;
  CMsgCell *local_1c;
  int local_18;
  STItemInfo *local_14;
  uint local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: LPPCK_AUCTION_SEARCH_BY_ITEMKEY_GP pPck@[???]
                       Unresolved local var: PCK_AUCTION_ITEM_LIST_PG packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar5,5,"In  onAUCTION_SEARCH_BY_ITEMKEY_GP");
  bVar4 = IsPointServer(this);
  if (bVar4) {
    local_24 = nsl::CMsgCell::GetPacket(pCell);
    PCK_AUCTION_ITEM_LIST_PG::PCK_AUCTION_ITEM_LIST_PG(&local_2065);
    pPVar1 = local_24 + 2;
    pPVar2 = local_24 + 1;
    pAVar6 = G_Auction();
    local_28 = Auction::SearchByItemId
                         (pAVar6,(PSearchByItemId)((int)&pPVar2->check_sum + 2),
                          (ulong *)((int)&pPVar1->sequence + 3),&local_2065.total_item_num,
                          &local_2065.item_num,local_2065.item_info);
    if (local_28 == 0) {
      local_2065.char_idx = *(int *)(local_24 + 1);
      local_2065.character_id = *(int *)((int)&local_24[1].sLength + 2);
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      local_2065.pay_type = (uchar)PVar7;
                    /* Unresolved local var: int i@[???] */
      for (local_18 = 0; local_18 < (int)(uint)local_2065.item_num; local_18 = local_18 + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_2065.item_info[local_18].item_info.item_id;
        pAVar6 = G_Auction();
        local_14 = Auction::GetItemInfo(pAVar6,itemId);
        if (local_14 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_10 = (uint)local_14->category_;
          pAVar6 = G_Auction();
          bVar4 = Auction::IsAvatarCategory(pAVar6,local_10);
          if (bVar4) {
            pAVar3 = local_2065.item_info + local_18;
            uiId = local_2065.item_info[local_18].item_info.add_info;
            pAVar6 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar6,uiId,&pAVar3->emblem_info);
            local_2065.item_info[local_18].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_2065.super_PACKET_HEADER,(0x3c - (uint)local_2065.item_num) * -0x89 + 0x203d
                );
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_20 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_1c = nsl::Message::getCellFromMessage(local_20);
      nsl::CMsgCell::operator<<(local_1c,&local_2065.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_1c);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_20);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_SEARCH_BY_ITEMKEY_GP");
    }
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"Out  onAUCTION_SEARCH_BY_ITEMKEY_GP:this is not point server");
    local_28 = 1;
  }
  return local_28;
}

// Address: 0x80787ae
// Name: HandlerFor_GP_::onAUCTION_SEARCH_BY_NOITEMKEY_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1062
// Evidence: ev_fbc58a9b4f4982e1adb022a5862e632a1bc790a042f4971aeb6d7fe33cb5ac03
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_SEARCH_BY_NOITEMKEY_GP(HandlerFor_GP_ * this, CMsgCell
   * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_SEARCH_BY_NOITEMKEY_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  int uiId;
  LPPACKET_HEADER pPVar1;
  AuctionItemInfo *pAVar2;
  bool bVar3;
  TraceLog *pTVar4;
  Auction *pAVar5;
  PAY_TYPE PVar6;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_ITEM_LIST_PG local_2065;
  DWORD local_28;
  LPPACKET_HEADER local_24;
  Message *local_20;
  CMsgCell *local_1c;
  int local_18;
  STItemInfo *local_14;
  uint local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: LPPCK_AUCTION_SEARCH_BY_NOITEMKEY_GP pPck@[???]
                       Unresolved local var: PCK_AUCTION_ITEM_LIST_PG packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"In  onAUCTION_SEARCH_BY_NOITEMKEY_GP");
  bVar3 = IsPointServer(this);
  if (bVar3) {
    local_24 = nsl::CMsgCell::GetPacket(pCell);
    PCK_AUCTION_ITEM_LIST_PG::PCK_AUCTION_ITEM_LIST_PG(&local_2065);
    pPVar1 = local_24 + 1;
    pAVar5 = G_Auction();
    local_28 = Auction::SearchByCategory
                         (pAVar5,(PSearchByCategory)((int)&pPVar1->check_sum + 2),
                          &local_2065.total_item_num,&local_2065.item_num,local_2065.item_info);
    if (local_28 == 0) {
      local_2065.char_idx = *(int *)(local_24 + 1);
      local_2065.character_id = *(int *)((int)&local_24[1].sLength + 2);
      pAVar5 = G_Auction();
      PVar6 = Auction::GetPayType(pAVar5);
      local_2065.pay_type = (uchar)PVar6;
                    /* Unresolved local var: int i@[???] */
      for (local_18 = 0; local_18 < (int)(uint)local_2065.item_num; local_18 = local_18 + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_2065.item_info[local_18].item_info.item_id;
        pAVar5 = G_Auction();
        local_14 = Auction::GetItemInfo(pAVar5,itemId);
        if (local_14 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_10 = (uint)local_14->category_;
          pAVar5 = G_Auction();
          bVar3 = Auction::IsAvatarCategory(pAVar5,local_10);
          if (bVar3) {
            pAVar2 = local_2065.item_info + local_18;
            uiId = local_2065.item_info[local_18].item_info.add_info;
            pAVar5 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar5,uiId,&pAVar2->emblem_info);
            local_2065.item_info[local_18].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_2065.super_PACKET_HEADER,(0x3c - (uint)local_2065.item_num) * -0x89 + 0x203d
                );
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_20 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_1c = nsl::Message::getCellFromMessage(local_20);
      nsl::CMsgCell::operator<<(local_1c,&local_2065.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_1c);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_20);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_SEARCH_BY_NOITEMKEY_GP");
    }
  }
  else {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"Out  onAUCTION_SEARCH_BY_NOITEMKEY_GP:this is not point server")
    ;
    local_28 = 1;
  }
  return local_28;
}

// Address: 0x8078a5a
// Name: HandlerFor_GP_::onAUCTION_MY_REGISTED_ITEM_INFO_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1131
// Evidence: ev_455faaf313fb69f9189701dc9c00b98e142b26619128e0afc2ea5b142b58fd72
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_MY_REGISTED_ITEM_INFO_GP(HandlerFor_GP_ * this,
   CMsgCell * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_MY_REGISTED_ITEM_INFO_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  int iVar1;
  ulong itemId;
  MyRegistedItemInfo *pMVar2;
  bool bVar3;
  TraceLog *pTVar4;
  DWORD DVar5;
  Auction *pAVar6;
  char *pcVar7;
  PAY_TYPE PVar8;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_MY_REGISTED_ITEM_INFO_PG local_dfe;
  int local_2c;
  int local_28;
  LPPACKET_HEADER local_24;
  Message *local_20;
  CMsgCell *local_1c;
  int local_18;
  STItemInfo *local_14;
  uint local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_MY_REGISTED_ITEM_INFO_PG packet@[???]
                       Unresolved local var: int packet_array_size@[???]
                       Unresolved local var: LPPCK_AUCTION_MY_REGISTED_ITEM_INFO_GP pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_28 = 0;
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"In  onAUCTION_MY_REGISTED_ITEM_INFO_GP");
  bVar3 = IsPointServer(this);
  if (bVar3) {
    PCK_AUCTION_MY_REGISTED_ITEM_INFO_PG::PCK_AUCTION_MY_REGISTED_ITEM_INFO_PG(&local_dfe);
    local_2c = 0x1e;
    local_24 = nsl::CMsgCell::GetPacket(pCell);
    iVar1 = *(int *)((int)&local_24[1].sLength + 2);
    pAVar6 = G_Auction();
    local_28 = Auction::GetMyRegistedItemInfo
                         (pAVar6,iVar1,&local_2c,local_dfe.my_registed_item_info);
    if (local_28 == 0) {
      local_dfe.char_idx = *(int *)(local_24 + 1);
      local_dfe.owner_id = *(int *)((int)&local_24[1].sLength + 2);
      pAVar6 = G_Auction();
      PVar8 = Auction::GetPayType(pAVar6);
      local_dfe.pay_type = (uchar)PVar8;
      local_dfe.item_num = (uchar)local_2c;
                    /* Unresolved local var: int i@[???] */
      for (local_18 = 0; local_18 < (int)(uint)local_dfe.item_num; local_18 = local_18 + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_dfe.my_registed_item_info[local_18].item_info.item_id;
        pAVar6 = G_Auction();
        local_14 = Auction::GetItemInfo(pAVar6,itemId);
        if (local_14 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_10 = (uint)local_14->category_;
          pAVar6 = G_Auction();
          bVar3 = Auction::IsAvatarCategory(pAVar6,local_10);
          if (bVar3) {
            pMVar2 = local_dfe.my_registed_item_info + local_18;
            iVar1 = local_dfe.my_registed_item_info[local_18].item_info.add_info;
            pAVar6 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar6,iVar1,&pMVar2->emblem_info);
            local_dfe.my_registed_item_info[local_18].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize(&local_dfe.super_PACKET_HEADER,(0x1e - local_2c) * -0x75 + 0xdd2);
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_20 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_1c = nsl::Message::getCellFromMessage(local_20);
      nsl::CMsgCell::operator<<(local_1c,&local_dfe.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_1c);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_20);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_MY_REGISTED_ITEM_INFO_GP");
      DVar5 = 0;
    }
    else {
      pcVar7 = nsl::GetErrorStr(local_28);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_MY_REGISTED_ITEM_INFO_GP, %s",pcVar7);
      DVar5 = 0;
    }
  }
  else {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar4,7,"Out  onAUCTION_MY_REGISTED_ITEM_INFO_GP:this is not point server");
    DVar5 = 1;
  }
  return DVar5;
}

// Address: 0x8078d22
// Name: HandlerFor_GP_::onAUCTION_MY_BIDDING_INFO_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1202
// Evidence: ev_896db9cbdbe8f3d102b92692520d13cc7ab68b6661d68ae09ae7991138907395
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_MY_BIDDING_INFO_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_MY_BIDDING_INFO_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  int iVar1;
  ulong itemId;
  MyBiddingItemInfo *pMVar2;
  bool bVar3;
  TraceLog *pTVar4;
  DWORD DVar5;
  Auction *pAVar6;
  char *pcVar7;
  PAY_TYPE PVar8;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_MY_BIDDING_INFO_PG local_1d95;
  int local_2c;
  int local_28;
  LPPACKET_HEADER local_24;
  Message *local_20;
  CMsgCell *local_1c;
  int local_18;
  STItemInfo *local_14;
  uint local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_MY_BIDDING_INFO_PG packet@[???]
                       Unresolved local var: int packet_array_size@[???]
                       Unresolved local var: LPPCK_AUCTION_MY_BIDDING_INFO_GP pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_28 = 0;
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"In  onAUCTION_MY_BIDDING_INFO_GP");
  bVar3 = IsPointServer(this);
  if (bVar3) {
    PCK_AUCTION_MY_BIDDING_INFO_PG::PCK_AUCTION_MY_BIDDING_INFO_PG(&local_1d95);
    local_2c = 0x3c;
    local_24 = nsl::CMsgCell::GetPacket(pCell);
    iVar1 = *(int *)((int)&local_24[1].sLength + 2);
    pAVar6 = G_Auction();
    local_28 = Auction::GetMyBiddingInfo(pAVar6,iVar1,&local_2c,local_1d95.my_bidding_item_info);
    if (local_28 == 0) {
      local_1d95.char_idx = *(int *)(local_24 + 1);
      local_1d95.buyer_id = *(int *)((int)&local_24[1].sLength + 2);
      pAVar6 = G_Auction();
      PVar8 = Auction::GetPayType(pAVar6);
      local_1d95.pay_type = (uchar)PVar8;
      local_1d95.item_num = (ushort)local_2c;
                    /* Unresolved local var: int i@[???] */
      for (local_18 = 0; local_18 < (int)(uint)local_1d95.item_num; local_18 = local_18 + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_1d95.my_bidding_item_info[local_18].item_info.item_id;
        pAVar6 = G_Auction();
        local_14 = Auction::GetItemInfo(pAVar6,itemId);
        if (local_14 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_10 = (uint)local_14->category_;
          pAVar6 = G_Auction();
          bVar3 = Auction::IsAvatarCategory(pAVar6,local_10);
          if (bVar3) {
            pMVar2 = local_1d95.my_bidding_item_info + local_18;
            iVar1 = local_1d95.my_bidding_item_info[local_18].item_info.add_info;
            pAVar6 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar6,iVar1,&pMVar2->emblem_info);
            local_1d95.my_bidding_item_info[local_18].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_1d95.super_PACKET_HEADER,(0x3c - local_2c) * -0x7d + 0x1d69);
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_20 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_1c = nsl::Message::getCellFromMessage(local_20);
      nsl::CMsgCell::operator<<(local_1c,&local_1d95.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_1c);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_20);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_MY_BIDDING_INFO_GP");
      DVar5 = 0;
    }
    else {
      pcVar7 = nsl::GetErrorStr(local_28);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_MY_BIDDING_INFO_GP, %s",pcVar7);
      DVar5 = 0;
    }
  }
  else {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"Out  onAUCTION_MY_BIDDING_INFO_GP:this is not point server");
    DVar5 = 1;
  }
  return DVar5;
}

// Address: 0x8078fea
// Name: HandlerFor_GP_::onAUCTION_MY_AUCTION_HISTORY_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1274
// Evidence: ev_96f35869590ecda873e9fb246917cd2735010078112f4f932f419710b11de4e0
/* DWARF original prototype: DWORD onAUCTION_MY_AUCTION_HISTORY_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_MY_AUCTION_HISTORY_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_MY_AUCTION_HISTORY_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_MY_AUCTION_HISTORY_GP");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_MY_AUCTION_HISTORY_GP:this is not point server");
  }
  return (uint)!bVar1;
}

// Address: 0x8079068
// Name: HandlerFor_GP_::onAUCTION_OPEN_PRIVATE_STORE_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1289
// Evidence: ev_7d660051dd1ca6acac2ccc9931709e744876aa226aff69b3a751886832b140be
/* DWARF original prototype: DWORD onAUCTION_OPEN_PRIVATE_STORE_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_OPEN_PRIVATE_STORE_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  int characterNum;
  memberIdentificationNumber_t mid;
  bool bVar1;
  TraceLog *pTVar2;
  LPPACKET_HEADER pPVar3;
  Auction *this_00;
  
                    /* Unresolved local var: LPPCK_AUCTION_OPEN_PRIVATE_STORE_GP pPck@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_OPEN_PRIVATE_STORE_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    pPVar3 = nsl::CMsgCell::GetPacket(pCell);
    characterNum = *(int *)((int)&pPVar3[1].sLength + 2);
    mid = *(memberIdentificationNumber_t *)(pPVar3 + 1);
    this_00 = G_Auction();
    Auction::OpenPrivateStore(this_00,mid,characterNum,(int *)((int)&pPVar3[1].check_sum + 2));
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_OPEN_PRIVATE_STORE_GP");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_OPEN_PRIVATE_STORE_GP:this is not point server");
  }
  return (uint)!bVar1;
}

// Address: 0x8079128
// Name: HandlerFor_GP_::onAUCTION_CLOSE_PRIVATE_STORE_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1308
// Evidence: ev_72507f3fbbbd1590f06ce04f4ad365e97ca0fe5a223d6cbcee8eed3749395c2e
/* DWARF original prototype: DWORD onAUCTION_CLOSE_PRIVATE_STORE_GP(HandlerFor_GP_ * this, CMsgCell
   * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_CLOSE_PRIVATE_STORE_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  memberIdentificationNumber_t mid;
  bool bVar1;
  TraceLog *pTVar2;
  LPPACKET_HEADER pPVar3;
  Auction *this_00;
  
                    /* Unresolved local var: LPPCK_AUCTION_CLOSE_PRIVATE_STORE_GP pPck@[???]
                       Unresolved local var: uint mId@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_CLOSE_PRIVATE_STORE_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    pPVar3 = nsl::CMsgCell::GetPacket(pCell);
    mid = *(memberIdentificationNumber_t *)(pPVar3 + 1);
    this_00 = G_Auction();
    Auction::ClosePrivateStore(this_00,mid);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_CLOSE_PRIVATE_STORE_GP");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_CLOSE_PRIVATE_STORE_GP:this is not point server")
    ;
  }
  return (uint)!bVar1;
}

// Address: 0x80791d8
// Name: HandlerFor_GP_::onAUCTION_CHECK_AUCION_READY_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1329
// Evidence: ev_a8bced458e10e079a4527054ea1752044ff2d883e570ab5fcbd20fe10de2bdb0
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_CHECK_AUCION_READY_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_CHECK_AUCION_READY_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  Zone *pZVar3;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_CHECK_AUCTION_READY_PG local_2b;
  GSArea *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: PCK_AUCTION_CHECK_AUCTION_READY_PG packet@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_CHECK_AUCION_READY_GP");
  bVar1 = IsPointServer(this);
  if (bVar1) {
    PCK_AUCTION_CHECK_AUCTION_READY_PG::PCK_AUCTION_CHECK_AUCTION_READY_PG(&local_2b);
    pZVar3 = G_Zone();
    local_18 = (GSArea *)pZVar3->mArea[0];
    local_2b.db_work_done = GSArea::IsServiceRunning(local_18);
    this_00 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_14 = nsl::CommonDataPool::getSendMessage(this_00,u);
    local_10 = nsl::Message::getCellFromMessage(local_14);
    nsl::CMsgCell::operator<<(local_10,&local_2b.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_10);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_14);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_CHECK_AUCION_READY_GP");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out  onAUCTION_CHECK_AUCION_READY_GP:this is not point server");
  }
  return (uint)!bVar1;
}

// Address: 0x80792f6
// Name: HandlerFor_GP_::onAUCTION_ASK_OWNER_IS_VIP_GP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1425
// Evidence: ev_5ee411082c6ec1c4ede4b861de5363fd49f29f0ca8c2b98135f4f90a833391c4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_ASK_OWNER_IS_VIP_GP(HandlerFor_GP_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GP_::onAUCTION_ASK_OWNER_IS_VIP_GP(HandlerFor_GP_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  __int64 auctionId;
  TraceLog *this_00;
  Auction *pAVar1;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  PCK_AUCTION_ASK_OWNER_IS_VIP_PG local_80;
  ROI_AverageKey local_44;
  OwnerInfo local_2c;
  LPPACKET_HEADER local_24;
  undefined1 local_1d;
  undefined4 local_1c;
  int local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: LPPCK_AUCTION_ASK_OWNER_IS_VIP_GP pPck@[???]
                       Unresolved local var: OwnerInfo ownerInfo@[???]
                       Unresolved local var: ROI_AverageKey roiAverageKey@[???]
                       Unresolved local var: char itemRefineValue@[???]
                       Unresolved local var: int AvePrice@[???]
                       Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_ASK_OWNER_IS_VIP_PG packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  this_00 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(this_00,5,"In  onAUCTION_ASK_OWNER_IS_VIP_GP");
  local_24 = nsl::CMsgCell::GetPacket(pCell);
  OwnerInfo::OwnerInfo(&local_2c);
  auctionId = *(__int64 *)((int)&local_24[1].sLength + 2);
  pAVar1 = G_Auction();
  Auction::IsOwnerVIP(pAVar1,auctionId,&local_2c);
  ROI_AverageKey::ROI_AverageKey(&local_44);
  local_1d = 0;
  local_1c = 0;
  itemId = *(ulong *)((int)&local_24[2].ack + 1);
  pAVar1 = G_Auction();
  local_18 = Auction::GetAveragePrice(pAVar1,itemId,'\0',&local_44,'\0',&local_2c.average_price);
  if (local_2c.average_price < 0) {
    local_2c.average_price = 0;
  }
  PCK_AUCTION_ASK_OWNER_IS_VIP_PG::PCK_AUCTION_ASK_OWNER_IS_VIP_PG(&local_80);
  local_80.char_idx = *(int *)(local_24 + 1);
  local_80.auction_id._4_4_ = *(undefined4 *)((int)&local_24[1].check_sum + 2);
  local_80.auction_id._0_4_ = *(undefined4 *)((int)&local_24[1].sLength + 2);
  local_80.is_vip = local_2c.is_vip;
  local_80.average_price = local_2c.average_price;
  local_80.buyer_id = *(int *)((int)&local_24[1].sequence + 2);
  strcpy(local_80.buyer_name,(char *)((int)&local_24[1].ack + 2));
  local_80.price = *(int *)((int)&local_24[2].sequence + 1);
  local_80.item_id = *(int *)((int)&local_24[2].ack + 1);
  this_01 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::getSendMessage(this_01,u);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_80.super_PACKET_HEADER);
  nsl::CMsgCell::PAD(local_10);
  nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_14);
  return 0;
}

// Address: 0x80794a1
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1462
// Evidence: ev_cb93a3dc53a9c8a0910126e021e3c673afedaab4dc3e1a019414936936577683
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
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

// Address: 0x807961a
// Name: _GLOBAL__I__ZN14HandlerFor_GP_19onAUCTION_REGIST_GPEPN3nsl8CMsgCellEPNS0_7TCPUserE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GP_JPN.cpp:1462
// Evidence: ev_9a1fc844e525522cd204f04dc73e9d083106de606cf5bb47a8ed6fc35421129e
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN14HandlerFor_GP_19onAUCTION_REGIST_GPEPN3nsl8CMsgCellEPNS0_7TCPUserE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

