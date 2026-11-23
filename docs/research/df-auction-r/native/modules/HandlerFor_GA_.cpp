/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8073fe4
// Name: HandlerFor_GA_::onAUCTION_REGIST_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:93
// Evidence: ev_434088329d4c557f8f742006a63dea236b2dfdb3b9eb9c16cc30259a1ef41659
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_REGIST_GA(HandlerFor_GA_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_REGIST_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  DWORD DVar3;
  GameDataPool *this_00;
  Zone *pZVar4;
  uint characKey;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  PACKET_HEADER local_2e;
  Character *local_1c;
  GSArea *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: Character * pCharacter@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_ACK_AG ackPck@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_REGIST_GA");
  bVar1 = IsGoldServer(this);
  if (bVar1) {
    this_00 = (GameDataPool *)
              nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_1c = GameDataPool::createCharacter(this_00);
    auction::Character::setPassiveTCPUser(local_1c,u);
    PCK_AUCTION_REGIST_ACK_AG::PCK_AUCTION_REGIST_ACK_AG((PCK_AUCTION_REGIST_ACK_AG *)&local_2e);
    pZVar4 = G_Zone();
    local_18 = (GSArea *)pZVar4->mArea[0];
    bVar1 = auction::Character::setArea(local_1c,0);
    if (bVar1) {
      local_2e.ack = 0;
      bVar1 = GSArea::IsServiceRunning(local_18);
      if (!bVar1) {
        local_2e.ack = 2;
      }
    }
    else {
      characKey = GSArea::GetSpareKey(local_18);
      auction::Character::setCharacKey(local_1c,characKey);
      auction::Character::setArea(local_1c,0);
      local_2e.ack = 1;
    }
    this_01 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_14 = nsl::CommonDataPool::getSendMessage(this_01,u);
    local_10 = nsl::Message::getCellFromMessage(local_14);
    nsl::CMsgCell::operator<<(local_10,&local_2e);
    nsl::CMsgCell::PAD(local_10);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_14);
    nsl::TCPUser::setBindedSession(u,true);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out  onAUCTION_REGIST_GA");
    DVar3 = 0;
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out onAUCTION_REGIST_GA:this is not gold server");
    DVar3 = 1;
  }
  return DVar3;
}

// Address: 0x80741a2
// Name: HandlerFor_GA_::onAUCTION_ASK_AVERAGE_PRICE_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:173
// Evidence: ev_c7e696f4e461ab813e8af4a57345c8f49ff80d9f9e233b0a061dd5a20c93c3fc
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_ASK_AVERAGE_PRICE_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_ASK_AVERAGE_PRICE_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  uchar itemUpgradeValue;
  ulong itemId;
  uint uVar1;
  bool bVar2;
  TraceLog *pTVar3;
  DWORD DVar4;
  Auction *pAVar5;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  char *pTotalNumberOfFound;
  ushort *pNumberOfFound;
  PCK_AUCTION_ITEM_LIST_AG local_2148;
  PCK_AUCTION_SEARCH_BY_ITEMKEY_GA local_10b;
  PCK_AUCTION_ASK_AVERAGE_PRICE_AG local_8a;
  ROI_AverageKey local_54;
  int local_3c;
  LPPACKET_HEADER local_38;
  undefined4 local_34;
  Message *local_30;
  CMsgCell *local_2c;
  int local_28;
  int local_24;
  int local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_ASK_AVERAGE_PRICE_AG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_ASK_AVERAGE_PRICE_GA pPck@[???]
                       Unresolved local var: ROI_AverageKey _roi_average_key@[???]
                       Unresolved local var: PCK_AUCTION_SEARCH_BY_ITEMKEY_GA min_pPck@[???]
                       Unresolved local var: PCK_AUCTION_ITEM_LIST_AG min_packet@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_3c = 0;
  PCK_AUCTION_ASK_AVERAGE_PRICE_AG::PCK_AUCTION_ASK_AVERAGE_PRICE_AG(&local_8a);
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"In  onAUCTION_ASK_AVERAGE_PRICE_GA");
  bVar2 = IsGoldServer(this);
  if (bVar2) {
    local_38 = nsl::CMsgCell::GetPacket(pCell);
    ROI_AverageKey::ROI_AverageKey(&local_54);
    local_54.baseItem_index = *(ulong *)((int)&local_38[1].check_sum + 2);
    local_54.option_category.field_0._high_category_key._0_4_ =
         *(undefined4 *)((int)&local_38[1].ack + 2);
    local_54.option_category.field_0._high_category_key._4_4_ = local_38[2].sLength;
    local_54.option_category.field_1 =
         (anon_union_4_2_d690c82b_for_ROI_Category_3)local_38[2].check_sum;
                    /* Unresolved local var: int i@[???] */
    for (local_28 = 0; local_28 < 3; local_28 = local_28 + 1) {
      *(ushort *)((int)&local_54.field_2 + local_28 * 2) =
           (ushort)*(byte *)((int)&local_38[1].sequence + local_28 + 3);
    }
    std::sort<short_int*>
              ((short *)&local_54.field_2.option_index_key,(short *)((int)&local_54.field_2 + 6));
    uVar1 = local_38[2].sequence;
    itemUpgradeValue = *(uchar *)((int)&local_38[1].sequence + 2);
    itemId = *(ulong *)((int)&local_38[1].check_sum + 2);
    pAVar5 = G_Auction();
    local_3c = Auction::GetAveragePrice
                         (pAVar5,itemId,itemUpgradeValue,&local_54,(uchar)uVar1,
                          &local_8a.average_price);
    local_8a.char_idx = *(int *)(local_38 + 1);
    local_8a.character_id = *(int *)((int)&local_38[1].sLength + 2);
    PCK_AUCTION_SEARCH_BY_ITEMKEY_GA::PCK_AUCTION_SEARCH_BY_ITEMKEY_GA(&local_10b);
    PCK_AUCTION_ITEM_LIST_AG::PCK_AUCTION_ITEM_LIST_AG(&local_2148);
    local_10b.tSearchByItemId.category = 0;
    local_10b.tSearchByItemId.itemIdNum = '\x01';
    local_10b.tSearchByItemId.startIndex = 0;
    local_10b.tSearchByItemId.upgradeStart = *(BYTE *)((int)&local_38[1].sequence + 2);
    local_10b.tSearchByItemId.upgradeEnd = *(BYTE *)((int)&local_38[1].sequence + 2);
    local_10b.item_id_array[0] = *(ulong *)((int)&local_38[1].check_sum + 2);
    local_10b.tSearchByItemId.ROI_Search_category_key.field_0._high_category_key._0_4_ =
         *(undefined4 *)((int)&local_38[1].ack + 2);
    local_10b.tSearchByItemId.ROI_Search_category_key.field_0._high_category_key._4_4_ =
         local_38[2].sLength;
    local_10b.tSearchByItemId.ROI_Search_category_key.field_1 =
         (anon_union_4_2_d690c82b_for_ROI_Category_3)local_38[2].check_sum;
    pAVar5 = G_Auction();
    pNumberOfFound = &local_2148.item_num;
    pTotalNumberOfFound = (char *)&local_2148.total_item_num;
    DVar4 = Auction::SearchByItemId
                      (pAVar5,&local_10b.tSearchByItemId,local_10b.item_id_array,
                       (uint *)pTotalNumberOfFound,pNumberOfFound,local_2148.item_info);
    if (DVar4 == 0) {
                    /* Unresolved local var: int i@[???] */
      local_24 = 0;
      local_34 = 0;
      while( true ) {
        if ((local_24 < (int)(uint)local_2148.item_num) && (local_24 < 3)) {
          bVar2 = true;
        }
        else {
          bVar2 = false;
        }
        if (!bVar2) break;
        local_8a.min_pirce[local_24] = local_2148.item_info[local_24].unit_price;
        local_8a.min_count[local_24] = local_2148.item_info[local_24].item_info.add_info;
        local_24 = local_24 + 1;
      }
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_30 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_2c = nsl::Message::getCellFromMessage(local_30);
      nsl::CMsgCell::operator<<(local_2c,&local_8a.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_2c);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_30);
                    /* Unresolved local var: int i@[???] */
      for (local_20 = 0; local_20 < 5; local_20 = local_20 + 1) {
        if (gmList[local_20] == *(int *)((int)&local_38[1].sLength + 2)) {
          pNumberOfFound = *(ushort **)((int)&local_38[1].sLength + 2);
          pTVar3 = nsl::G_TraceLog();
          pTotalNumberOfFound = "ACK ASK_AVERAGE_PRICE_GA";
          nsl::TraceLog::sysLog
                    (pTVar3,5,"Trace Auction Delay, %s(%d)","ACK ASK_AVERAGE_PRICE_GA",
                     pNumberOfFound);
          break;
        }
      }
      pTVar3 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar3,5,"Out onAUCTION_ASK_AVERAGE_PRICE_GA",pTotalNumberOfFound,pNumberOfFound);
      DVar4 = 0;
    }
  }
  else {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar3,7,"Out onAUCTION_ASK_AVERAGE_PRICE_GA:this is not gold server");
    DVar4 = 1;
  }
  return DVar4;
}

// Address: 0x807453e
// Name: HandlerFor_GA_::onAUCTION_ASK_REGISTED_ITEM_NUM_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:273
// Evidence: ev_bf874432796fb268f1a5976ef6cf38316e2759fb3a83c23ba895a9706bd5771e
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_ASK_REGISTED_ITEM_NUM_GA(HandlerFor_GA_ * this,
   CMsgCell * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_ASK_REGISTED_ITEM_NUM_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  undefined4 uVar1;
  bool bVar2;
  TraceLog *pTVar3;
  DWORD DVar4;
  Script *this_00;
  int iVar5;
  NSLDBThread *pNVar6;
  Auction *pAVar7;
  STItemInfo *pSVar8;
  CommonDataPool *this_01;
  int in_GS_OFFSET;
  PCK_AUCTION_ASK_REGISTED_ITEM_NUM_AG local_5f;
  undefined4 local_20;
  LPPACKET_HEADER local_1c;
  Message *local_18;
  CMsgCell *local_14;
  int local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_ASK_REGISTED_ITEM_NUM_AG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_ASK_REGISTED_ITEM_NUM_GA pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_20 = 0;
  PCK_AUCTION_ASK_REGISTED_ITEM_NUM_AG::PCK_AUCTION_ASK_REGISTED_ITEM_NUM_AG(&local_5f);
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"In  onAUCTION_ASK_REGISTED_ITEM_NUM_GA");
  bVar2 = IsGoldServer(this);
  if (bVar2) {
    local_1c = nsl::CMsgCell::GetPacket(pCell);
    this_00 = nsl::G_Script();
    iVar5 = nsl::Script::findIntValue(this_00,1,0xd);
    pNVar6 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    if (pNVar6->mQueueSize < iVar5) {
      iVar5 = *(int *)((int)&local_1c[1].sLength + 2);
      pAVar7 = G_Auction();
      iVar5 = Auction::GetNowRegistedItemNum(pAVar7,iVar5);
      local_5f.now_registed_num = (short)iVar5;
    }
    else {
      local_5f.now_registed_num = -1;
    }
    itemId = *(ulong *)((int)&local_1c[1].sequence + 1);
    pAVar7 = G_Auction();
    pSVar8 = Auction::GetItemInfo(pAVar7,itemId);
    if (pSVar8 == (STItemInfo *)0x0) {
      local_5f.now_registed_num = -2;
    }
    local_5f.char_idx = *(int *)(local_1c + 1);
    local_5f.character_id = *(int *)((int)&local_1c[1].sLength + 2);
    local_5f.inven_type = *(uchar *)((int)&local_1c[1].check_sum + 2);
    local_5f.slot_no = *(ushort *)((int)&local_1c[1].check_sum + 3);
    local_5f.item_id = *(ulong *)((int)&local_1c[1].sequence + 1);
    local_5f.add_info = *(int *)((int)&local_1c[1].ack + 1);
    local_5f.price = *(int *)&local_1c[2].msg_no;
    local_5f.instant_price = *(int *)((int)&local_1c[2].sLength + 3);
    local_5f.unit_price = *(int *)((int)&local_1c[2].check_sum + 3);
    local_5f.ROI_Category_Key.field_0._high_category_key._0_4_ =
         *(undefined4 *)((int)&local_1c[2].sequence + 3);
    local_5f.ROI_Category_Key.field_0._high_category_key._4_4_ =
         *(undefined4 *)((int)&local_1c[2].ack + 3);
    local_5f.ROI_Category_Key.field_1 =
         *(anon_union_4_2_d690c82b_for_ROI_Category_3 *)((int)&local_1c[3].sLength + 1);
    this_01 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_18 = nsl::CommonDataPool::getSendMessage(this_01,u);
    local_14 = nsl::Message::getCellFromMessage(local_18);
    nsl::CMsgCell::operator<<(local_14,&local_5f.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_14);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_18);
                    /* Unresolved local var: int i@[???] */
    for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
      if (gmList[local_10] == *(int *)((int)&local_1c[1].sLength + 2)) {
        uVar1 = *(undefined4 *)((int)&local_1c[1].sLength + 2);
        pTVar3 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar3,5,"Trace Auction Delay, %s(%d)","ACK ASK_REGISTED_ITEM_NUM_GA",uVar1);
        break;
      }
    }
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar3,5,"Out onAUCTION_ASK_REGISTED_ITEM_NUM_GA");
    DVar4 = 0;
  }
  else {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar3,7,"Out onAUCTION_ASK_REGISTED_ITEM_NUM_GA:this is not gold server")
    ;
    DVar4 = 1;
  }
  return DVar4;
}

// Address: 0x80747aa
// Name: HandlerFor_GA_::onAUCTION_REGIST_ITEM_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:344
// Evidence: ev_71382f47bf15ee582556b5fbd8db03c70de62011e721a3a96192111ac0be14b6
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_REGIST_ITEM_GA(HandlerFor_GA_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_REGIST_ITEM_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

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
  PCK_AUCTION_LOG_MESSAGE_AG local_93;
  PCK_AUCTION_REGIST_RESULT_AG local_5c;
  DWORD local_40;
  LPPACKET_HEADER local_3c;
  uint local_38;
  STItemInfo *local_34;
  Message *local_30;
  CMsgCell *local_2c;
  Message *local_28;
  CMsgCell *local_24;
  int local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: LPPCK_AUCTION_REGIST_ITEM_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_LOG_MESSAGE_AG log_packet@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_RESULT_AG result_packet@[???]
                       Unresolved local var: int item_category@[???] */
  local_40 = 0;
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar7,5,"In  onAUCTION_REGIST_ITEM_GA");
  bVar6 = IsGoldServer(this);
  if (bVar6) {
    pSVar9 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar9,0);
    local_3c = nsl::CMsgCell::GetPacket(pCell);
    ROI_Category::_sort((ROI_Category *)((int)&local_3c[8].check_sum + 3));
    PrintDnfItemInfo((DnfItemInfo *)((int)&local_3c[2].sequence + 2),this->mpSzBuffer);
    uVar1 = *(undefined4 *)((int)&local_3c[1].sLength + 2);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,5,"onAUCTION_REGIST_ITEM_GA(), before RegistItem(), o_id : %d , item : %s",
               uVar1,this->mpSzBuffer);
    PCK_AUCTION_LOG_MESSAGE_AG::PCK_AUCTION_LOG_MESSAGE_AG(&local_93);
    local_93.char_idx = *(int *)(local_3c + 1);
    local_93.auction_id._0_4_ = 0;
    local_93.auction_id._4_4_ = 0;
    local_93.auction_log_type = '\0';
    local_93.character_id = *(int *)((int)&local_3c[1].sLength + 2);
    local_93.price = *(int *)((int)&local_3c[2].sLength + 2);
    local_93.item_id = *(ulong *)((int)&local_3c[2].sequence + 3);
    local_93.uniItemAttr = *(uchar *)((int)&local_3c[2].ack + 3);
    local_93.add_info = *(int *)(local_3c + 3);
    local_93.endurance = *(ushort *)((int)&local_3c[3].sLength + 2);
    local_93.extendInfo = local_3c[3].check_sum;
    pPVar2 = local_3c + 9;
    pPVar3 = local_3c + 8;
    iVar11 = *(int *)((int)&local_3c[8].sLength + 3);
    black_point = *(uint *)((int)&local_3c[7].check_sum + 3);
    instantPrice = *(int *)((int)&local_3c[2].check_sum + 2);
    price = *(int *)((int)&local_3c[2].sLength + 2);
    userType = *(char *)((int)&local_3c[2].sLength + 1);
    pPVar4 = local_3c + 1;
    ownerId = *(int *)((int)&local_3c[1].sLength + 2);
    pAVar10 = G_Auction();
    local_40 = Auction::RegistItem(pAVar10,ownerId,(char *)((int)&pPVar4->check_sum + 2),userType,
                                   price,instantPrice,black_point,iVar11,
                                   (ROI_Category *)((int)&pPVar3->check_sum + 3),
                                   (char *)((int)&pPVar2->sLength + 1),
                                   *(DnfItemInfo *)((int)&local_3c[2].sequence + 2),
                                   &local_93.auction_id,0,-1,(char *)0x0,false);
    PCK_AUCTION_REGIST_RESULT_AG::PCK_AUCTION_REGIST_RESULT_AG(&local_5c);
    local_5c.char_idx = *(int *)(local_3c + 1);
    local_5c.owner_id = *(int *)((int)&local_3c[1].sLength + 2);
    local_38 = 0xffffffff;
    if (local_40 == 0) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
      local_5c.regist_result = '\x01';
      itemId = *(ulong *)((int)&local_3c[2].sequence + 3);
      pAVar10 = G_Auction();
      local_34 = Auction::GetItemInfo(pAVar10,itemId);
      if (local_34 != (STItemInfo *)0x0) {
        local_38 = (uint)local_34->category_;
        pAVar10 = G_Auction();
        bVar6 = Auction::IsAvatarCategory(pAVar10,local_38);
        if (bVar6) {
          pPVar2 = local_3c + 5;
          iVar11 = *(int *)(local_3c + 3);
          pAVar10 = G_Auction();
          Auction::AddAvatarEmblemInfo
                    (pAVar10,iVar11,(stAvatarEmblemInfo_t *)((int)&pPVar2->sequence + 1));
          pPVar2 = local_3c + 7;
          iVar11 = *(int *)(local_3c + 3);
          pAVar10 = G_Auction();
          Auction::AddAvatarExpansionInfo
                    (pAVar10,iVar11,(stAvatarExpansionInfo_t *)((int)&pPVar2->sLength + 3));
        }
      }
    }
    else {
      local_5c.regist_result = '\0';
      local_93.auction_log_type = '\x01';
      pSVar9 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar9,0,local_40);
      pAVar10 = G_Auction();
      iVar11 = Auction::TransErrToReason(pAVar10,local_40);
      local_5c.result_because = (uchar)iVar11;
      pAVar10 = G_Auction();
      iVar11 = Auction::TransErrToReason(pAVar10,local_40);
      local_93.result_because = (uchar)iVar11;
    }
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_30 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_2c = nsl::Message::getCellFromMessage(local_30);
    nsl::CMsgCell::operator<<(local_2c,&local_93.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_2c);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_30);
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_28 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_24 = nsl::Message::getCellFromMessage(local_28);
    nsl::CMsgCell::operator<<(local_24,&local_5c.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_24);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_28);
                    /* Unresolved local var: int i@[???] */
    for (local_20 = 0; local_20 < 5; local_20 = local_20 + 1) {
      if (gmList[local_20] == *(int *)((int)&local_3c[1].sLength + 2)) {
        uVar1 = *(undefined4 *)((int)&local_3c[1].sLength + 2);
        pTVar7 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog(pTVar7,5,"Trace Auction Delay, %s(%d)","ACK REGIST_ITEM_GA",uVar1);
        break;
      }
    }
    uVar5 = local_93.auction_id._4_4_;
    uVar1 = (undefined4)local_93.auction_id;
    if (local_40 == 0) {
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar7,5,"Out onAUCTION_REGIST_ITEM_GA, auction_id : %llu",uVar1,uVar5);
    }
    else {
      if (local_40 == 9) {
        pcVar13 = nsl::GetErrorStr(9);
        uVar5 = local_93.auction_id._4_4_;
        uVar1 = (undefined4)local_93.auction_id;
        pTVar7 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar7,7,"Out onAUCTION_REGIST_ITEM_GA , auction_id : %llu, %s",uVar1,uVar5,
                   pcVar13);
        return local_40;
      }
      pcVar13 = nsl::GetErrorStr(local_40);
      uVar5 = local_93.auction_id._4_4_;
      uVar1 = (undefined4)local_93.auction_id;
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar7,5,"Out onAUCTION_REGIST_ITEM_GA , auction_id : %llu, %s",uVar1,uVar5,pcVar13
                );
    }
    DVar8 = 0;
  }
  else {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"Out onAUCTION_REGIST_ITEM_GA:this is not gold server");
    DVar8 = 1;
  }
  return DVar8;
}

// Address: 0x8074d6c
// Name: HandlerFor_GA_::onAUCTION_REGIST_CANCEL_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:521
// Evidence: ev_3e18a921004e6e6bf29f1c2ad1086ff0b926a703d51fbed637ef5c29fc1fd17c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_REGIST_CANCEL_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_REGIST_CANCEL_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  undefined4 uVar1;
  undefined4 uVar2;
  __int64 auctionId;
  bool bVar3;
  TraceLog *pTVar4;
  DWORD DVar5;
  StatisticsCollector *pSVar6;
  Auction *pAVar7;
  int iVar8;
  CommonDataPool *this_00;
  char *pcVar9;
  int in_GS_OFFSET;
  undefined4 uVar10;
  PCK_AUCTION_REGIST_CANCEL_RESULT_AG local_4c;
  int local_30;
  LPPACKET_HEADER local_2c;
  Message *local_28;
  CMsgCell *local_24;
  int local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: LPPCK_AUCTION_REGIST_CANCEL_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_REGIST_CANCEL_RESULT_AG
                       cancel_result_packet@[???] */
  local_30 = 0;
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"In  onAUCTION_REGIST_CANCEL_GA");
  bVar3 = IsGoldServer(this);
  if (bVar3) {
    pSVar6 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar6,1);
    local_2c = nsl::CMsgCell::GetPacket(pCell);
    uVar10 = *(undefined4 *)((int)&local_2c[1].check_sum + 2);
    uVar1 = *(undefined4 *)((int)&local_2c[1].sequence + 2);
    uVar2 = *(undefined4 *)((int)&local_2c[1].sLength + 2);
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar4,5,
               "onAUCTION_REGIST_CANCEL_GA(), before RegistCancel(), o_id : %d, au_id : %llu",uVar2,
               uVar10,uVar1);
    PCK_AUCTION_REGIST_CANCEL_RESULT_AG::PCK_AUCTION_REGIST_CANCEL_RESULT_AG(&local_4c);
    local_4c.char_idx = *(int *)(local_2c + 1);
    local_4c.owner_id = *(int *)((int)&local_2c[1].sLength + 2);
    pcVar9 = *(char **)((int)&local_2c[1].sequence + 2);
    auctionId = *(__int64 *)((int)&local_2c[1].check_sum + 2);
    iVar8 = *(int *)((int)&local_2c[1].sLength + 2);
    pAVar7 = G_Auction();
    local_30 = Auction::RegistCancel(pAVar7,iVar8,auctionId);
    if (local_30 == 0) {
      local_4c.cancel_result = '\x01';
    }
    else {
      local_4c.cancel_result = '\0';
      pSVar6 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar6,1,local_30);
      pAVar7 = G_Auction();
      iVar8 = Auction::TransErrToReason(pAVar7,local_30);
      local_4c.result_because = (uchar)iVar8;
    }
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
    this_00 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_28 = nsl::CommonDataPool::getSendMessage(this_00,u);
    local_24 = nsl::Message::getCellFromMessage(local_28);
    nsl::CMsgCell::operator<<(local_24,&local_4c.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_24);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_28);
                    /* Unresolved local var: int i@[???] */
    for (local_20 = 0; local_20 < 5; local_20 = local_20 + 1) {
      if (gmList[local_20] == *(int *)((int)&local_2c[1].sLength + 2)) {
        uVar10 = *(undefined4 *)((int)&local_2c[1].sLength + 2);
        pTVar4 = nsl::G_TraceLog();
        pcVar9 = "ACK REGIST_ITEM_GA";
        nsl::TraceLog::sysLog(pTVar4,5,"Trace Auction Delay, %s(%d)","ACK REGIST_ITEM_GA",uVar10);
        break;
      }
    }
    if (local_30 == 0) {
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,5,"Out onAUCTION_REGIST_CANCEL_GA",pcVar9,uVar10);
    }
    else {
      pcVar9 = nsl::GetErrorStr(local_30);
      uVar1 = *(undefined4 *)((int)&local_2c[1].check_sum + 2);
      uVar2 = *(undefined4 *)((int)&local_2c[1].sequence + 2);
      uVar10 = *(undefined4 *)((int)&local_2c[1].sLength + 2);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar4,5,"Out onAUCTION_REGIST_CANCEL_GA, owner:%d, auId:%llu, %s",uVar10,uVar1,
                 uVar2,pcVar9);
    }
    DVar5 = 0;
  }
  else {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"Out onAUCTION_REGIST_CANCEL_GA:this is not gold server");
    DVar5 = 1;
  }
  return DVar5;
}

// Address: 0x8075006
// Name: HandlerFor_GA_::onAUCTION_BIDDING_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:637
// Evidence: ev_32ab17486b0a450d85345706455b91933564ee25f37dc50cde5069507b099ff1
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_BIDDING_GA(HandlerFor_GA_ * this, CMsgCell * pCell,
   TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_BIDDING_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  __int64 *p_Var1;
  undefined4 uVar2;
  undefined4 uVar3;
  ulong itemId;
  int buyerId;
  __int64 auctionId;
  LPPACKET_HEADER pPVar4;
  bool bVar5;
  TraceLog *pTVar6;
  DWORD DVar7;
  StatisticsCollector *pSVar8;
  Auction *pAVar9;
  Script *this_00;
  int iVar10;
  NSLDBThread *pNVar11;
  CommonDataPool *pCVar12;
  int in_GS_OFFSET;
  char *pcVar13;
  undefined4 uVar14;
  PCK_AUCTION_LOG_MESSAGE_AG local_bf;
  PCK_AUCTION_BIDDING_RESULT_AG local_88;
  char local_60 [32];
  int local_40;
  int local_3c;
  LPPACKET_HEADER local_38;
  AuctionDictionaryData *local_34;
  Message *local_30;
  CMsgCell *local_2c;
  Message *local_28;
  CMsgCell *local_24;
  int local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_BIDDING_RESULT_AG packet@[???]
                       Unresolved local var: LPPCK_AUCTION_BIDDING_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_LOG_MESSAGE_AG log_packet@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_data@[???]
                       Unresolved local var: int temp_result_price@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_3c = 0;
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar6,5,"In  onAUCTION_BIDDING_GA");
  bVar5 = IsGoldServer(this);
  if (bVar5) {
    pSVar8 = G_StatisticsCollector();
    StatisticsCollector::IncTryCnt(pSVar8,2);
    PCK_AUCTION_BIDDING_RESULT_AG::PCK_AUCTION_BIDDING_RESULT_AG(&local_88);
    local_38 = nsl::CMsgCell::GetPacket(pCell);
    uVar2 = *(undefined4 *)((int)&local_38[2].check_sum + 1);
    uVar3 = *(undefined4 *)((int)&local_38[2].sequence + 1);
    uVar14 = *(undefined4 *)((int)&local_38[2].sLength + 1);
    pcVar13 = *(char **)((int)&local_38[1].sLength + 2);
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar6,5,
               "onAUCTION_BIDDING_GA(), before Bidding(), b_id : %d , price : %d, au_id : %llu",
               pcVar13,uVar14,uVar2,uVar3);
    PCK_AUCTION_LOG_MESSAGE_AG::PCK_AUCTION_LOG_MESSAGE_AG(&local_bf);
    local_bf.char_idx = *(int *)(local_38 + 1);
    local_bf.auction_log_type = '\x02';
    local_bf.price = *(int *)((int)&local_38[2].sLength + 1);
    local_bf.auction_id._4_4_ = *(undefined4 *)((int)&local_38[2].sequence + 1);
    local_bf.auction_id._0_4_ = *(undefined4 *)((int)&local_38[2].check_sum + 1);
    itemId = *(ulong *)((int)&local_38[2].check_sum + 1);
    pAVar9 = G_Auction();
    local_34 = Auction::GetAuctionDicData(pAVar9,itemId);
    if (local_34 != (AuctionDictionaryData *)0x0) {
      local_bf.character_id = local_34->owner_id;
      local_bf.item_id = (local_34->item_info).item_id;
    }
    local_40 = 0;
    this_00 = nsl::G_Script();
    iVar10 = nsl::Script::findIntValue(this_00,1,0xd);
    pNVar11 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    if (pNVar11->mQueueSize < iVar10) {
                    /* Unresolved local var: char[32] temp_id@[???] */
      iVar10 = *(int *)((int)&local_38[2].sLength + 1);
      p_Var1 = (__int64 *)((int)&local_38[2].check_sum + 1);
      pcVar13 = *(char **)p_Var1;
      uVar14 = *(undefined4 *)((int)&local_38[2].sequence + 1);
      auctionId = *p_Var1;
      pPVar4 = local_38 + 1;
      buyerId = *(int *)((int)&local_38[1].sLength + 2);
      pAVar9 = G_Auction();
      local_3c = Auction::Bidding(pAVar9,buyerId,(char *)((int)&pPVar4->check_sum + 2),auctionId,
                                  iVar10,local_60,&local_40);
    }
    else {
      local_3c = 0x31;
    }
    if (local_3c == 0) {
      local_88.bidding_result = '\x01';
    }
    else {
      local_88.bidding_result = '\0';
      local_bf.auction_log_type = '\x03';
      pcVar13 = nsl::GetErrorStr(local_3c);
      pTVar6 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar6,5,"onAUCTION_BIDDING_GA, G_Auction()->Bidding() %s",pcVar13);
      pSVar8 = G_StatisticsCollector();
      StatisticsCollector::IncFailCnt(pSVar8,2,local_3c);
      pAVar9 = G_Auction();
      iVar10 = Auction::TransErrToReason(pAVar9,local_3c);
      local_88.result_because = (uchar)iVar10;
    }
    local_88.char_idx = *(int *)(local_38 + 1);
    local_88.buyer_id = *(int *)((int)&local_38[1].sLength + 2);
    local_88.auction_id._4_4_ = *(undefined4 *)((int)&local_38[2].sequence + 1);
    local_88.auction_id._0_4_ = *(undefined4 *)((int)&local_38[2].check_sum + 1);
    local_88.price = *(int *)((int)&local_38[2].sLength + 1);
                    /* Unresolved local var: Message * newMsg@[???]
                       Unresolved local var: CMsgCell * newCell@[???] */
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_28 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_24 = nsl::Message::getCellFromMessage(local_28);
    nsl::CMsgCell::operator<<(local_24,&local_bf.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_24);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_28);
    pCVar12 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_30 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
    local_2c = nsl::Message::getCellFromMessage(local_30);
    nsl::CMsgCell::operator<<(local_2c,&local_88.super_PACKET_HEADER);
    nsl::CMsgCell::PAD(local_2c);
    nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_30);
                    /* Unresolved local var: int i@[???] */
    for (local_20 = 0; local_20 < 5; local_20 = local_20 + 1) {
      if (gmList[local_20] == *(int *)((int)&local_38[1].sLength + 2)) {
        uVar14 = *(undefined4 *)((int)&local_38[1].sLength + 2);
        pTVar6 = nsl::G_TraceLog();
        pcVar13 = "ACK BIDDING_GA";
        nsl::TraceLog::sysLog(pTVar6,5,"Trace Auction Delay, %s(%d)","ACK BIDDING_GA",uVar14);
        break;
      }
    }
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar6,5,"Out onAUCTION_BIDDING_GA",pcVar13,uVar14);
    DVar7 = 0;
  }
  else {
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar6,7,"Out onAUCTION_BIDDING_GA:this is not gold server");
    DVar7 = 1;
  }
  return DVar7;
}

// Address: 0x8075438
// Name: HandlerFor_GA_::onAUCTION_SEARCH_BY_ITEMKEY_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1130
// Evidence: ev_35293a11366e382bb4f01cccf4e7ff6d2c22fc4e5d644c3b4e9f9595ca12cb52
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_SEARCH_BY_ITEMKEY_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_SEARCH_BY_ITEMKEY_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  int iVar1;
  LPPACKET_HEADER pPVar2;
  LPPACKET_HEADER pPVar3;
  AuctionItemInfo *pAVar4;
  bool bVar5;
  TraceLog *pTVar6;
  Auction *pAVar7;
  PAY_TYPE PVar8;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  char *pTotalNumberOfFound;
  ushort *pNumberOfFound;
  PCK_AUCTION_ITEM_LIST_AG local_2069;
  DWORD local_2c;
  LPPACKET_HEADER local_28;
  Message *local_24;
  CMsgCell *local_20;
  int local_1c;
  STItemInfo *local_18;
  uint local_14;
  int local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: LPPCK_AUCTION_SEARCH_BY_ITEMKEY_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_ITEM_LIST_AG packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar6,5,"In  onAUCTION_SEARCH_BY_ITEMKEY_GA");
  bVar5 = IsGoldServer(this);
  if (bVar5) {
    local_28 = nsl::CMsgCell::GetPacket(pCell);
    PCK_AUCTION_ITEM_LIST_AG::PCK_AUCTION_ITEM_LIST_AG(&local_2069);
    pPVar2 = local_28 + 2;
    pPVar3 = local_28 + 1;
    pAVar7 = G_Auction();
    pNumberOfFound = &local_2069.item_num;
    pTotalNumberOfFound = (char *)&local_2069.total_item_num;
    local_2c = Auction::SearchByItemId
                         (pAVar7,(PSearchByItemId)((int)&pPVar3->check_sum + 2),
                          (ulong *)((int)&pPVar2->sequence + 3),(uint *)pTotalNumberOfFound,
                          pNumberOfFound,local_2069.item_info);
    if (local_2c == 0) {
      local_2069.char_idx = *(int *)(local_28 + 1);
      local_2069.character_id = *(int *)((int)&local_28[1].sLength + 2);
      pAVar7 = G_Auction();
      PVar8 = Auction::GetPayType(pAVar7);
      local_2069.pay_type = (uchar)PVar8;
                    /* Unresolved local var: int i@[???] */
      for (local_1c = 0; local_1c < (int)(uint)local_2069.item_num; local_1c = local_1c + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_2069.item_info[local_1c].item_info.item_id;
        pAVar7 = G_Auction();
        local_18 = Auction::GetItemInfo(pAVar7,itemId);
        if (local_18 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_14 = (uint)local_18->category_;
          pAVar7 = G_Auction();
          bVar5 = Auction::IsAvatarCategory(pAVar7,local_14);
          if (bVar5) {
            pAVar4 = local_2069.item_info + local_1c;
            iVar1 = local_2069.item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar7,iVar1,&pAVar4->emblem_info);
            pAVar4 = local_2069.item_info + local_1c;
            iVar1 = local_2069.item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarExpansionInfo(pAVar7,iVar1,&pAVar4->expansion);
            local_2069.item_info[local_1c].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_2069.super_PACKET_HEADER,(0x3c - (uint)local_2069.item_num) * -0x89 + 0x203d
                );
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_24 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_20 = nsl::Message::getCellFromMessage(local_24);
      nsl::CMsgCell::operator<<(local_20,&local_2069.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_20);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
                    /* Unresolved local var: int i@[???] */
      for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
        if (gmList[local_10] == *(int *)((int)&local_28[1].sLength + 2)) {
          pNumberOfFound = *(ushort **)((int)&local_28[1].sLength + 2);
          pTVar6 = nsl::G_TraceLog();
          pTotalNumberOfFound = "ACK SEARCH_BY_ITEMKEY_GA";
          nsl::TraceLog::sysLog
                    (pTVar6,5,"Trace Auction Delay, %s(%d)","ACK SEARCH_BY_ITEMKEY_GA",
                     pNumberOfFound);
          break;
        }
      }
      pTVar6 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar6,5,"Out onAUCTION_SEARCH_BY_ITEMKEY_GA",pTotalNumberOfFound,pNumberOfFound);
    }
  }
  else {
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar6,7,"Out onAUCTION_SEARCH_BY_ITEMKEY_GA:this is not gold server");
    local_2c = 1;
  }
  return local_2c;
}

// Address: 0x8075794
// Name: HandlerFor_GA_::onAUCTION_SEARCH_BY_NOITEMKEY_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1248
// Evidence: ev_972dc4185ac0f054d35cc41793c1cff050a5e579ce9ac9f5d2749506c5abc89e
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_SEARCH_BY_NOITEMKEY_GA(HandlerFor_GA_ * this, CMsgCell
   * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_SEARCH_BY_NOITEMKEY_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  ulong itemId;
  int iVar1;
  LPPACKET_HEADER pPVar2;
  AuctionItemInfo *pAVar3;
  bool bVar4;
  TraceLog *pTVar5;
  Auction *pAVar6;
  PAY_TYPE PVar7;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  char *pNumberOfFound;
  AuctionItemInfo *pOutAuctionItemInfoArray;
  PCK_AUCTION_ITEM_LIST_AG local_2069;
  DWORD local_2c;
  LPPACKET_HEADER local_28;
  Message *local_24;
  CMsgCell *local_20;
  int local_1c;
  STItemInfo *local_18;
  uint local_14;
  int local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: LPPCK_AUCTION_SEARCH_BY_NOITEMKEY_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_ITEM_LIST_AG packet@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar5,5,"In  onAUCTION_SEARCH_BY_NOITEMKEY_GA");
  bVar4 = IsGoldServer(this);
  if (bVar4) {
    local_28 = nsl::CMsgCell::GetPacket(pCell);
    PCK_AUCTION_ITEM_LIST_AG::PCK_AUCTION_ITEM_LIST_AG(&local_2069);
    pPVar2 = local_28 + 1;
    pAVar6 = G_Auction();
    pOutAuctionItemInfoArray = local_2069.item_info;
    pNumberOfFound = (char *)&local_2069.item_num;
    local_2c = Auction::SearchByCategory
                         (pAVar6,(PSearchByCategory)((int)&pPVar2->check_sum + 2),
                          &local_2069.total_item_num,(ushort *)pNumberOfFound,
                          pOutAuctionItemInfoArray);
    if (local_2c == 0) {
      local_2069.char_idx = *(int *)(local_28 + 1);
      local_2069.character_id = *(int *)((int)&local_28[1].sLength + 2);
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      local_2069.pay_type = (uchar)PVar7;
                    /* Unresolved local var: int i@[???] */
      for (local_1c = 0; local_1c < (int)(uint)local_2069.item_num; local_1c = local_1c + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_2069.item_info[local_1c].item_info.item_id;
        pAVar6 = G_Auction();
        local_18 = Auction::GetItemInfo(pAVar6,itemId);
        if (local_18 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_14 = (uint)local_18->category_;
          pAVar6 = G_Auction();
          bVar4 = Auction::IsAvatarCategory(pAVar6,local_14);
          if (bVar4) {
            pAVar3 = local_2069.item_info + local_1c;
            iVar1 = local_2069.item_info[local_1c].item_info.add_info;
            pAVar6 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar6,iVar1,&pAVar3->emblem_info);
            pAVar3 = local_2069.item_info + local_1c;
            iVar1 = local_2069.item_info[local_1c].item_info.add_info;
            pAVar6 = G_Auction();
            Auction::GetAvatarExpansionInfo(pAVar6,iVar1,&pAVar3->expansion);
            local_2069.item_info[local_1c].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_2069.super_PACKET_HEADER,(0x3c - (uint)local_2069.item_num) * -0x89 + 0x203d
                );
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_24 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_20 = nsl::Message::getCellFromMessage(local_24);
      nsl::CMsgCell::operator<<(local_20,&local_2069.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_20);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
                    /* Unresolved local var: int i@[???] */
      for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
        if (gmList[local_10] == *(int *)((int)&local_28[1].sLength + 2)) {
          pOutAuctionItemInfoArray = *(AuctionItemInfo **)((int)&local_28[1].sLength + 2);
          pTVar5 = nsl::G_TraceLog();
          pNumberOfFound = "ACK SEARCH_BY_NOITEMKEY_GA";
          nsl::TraceLog::sysLog
                    (pTVar5,5,"Trace Auction Delay, %s(%d)","ACK SEARCH_BY_NOITEMKEY_GA",
                     pOutAuctionItemInfoArray);
          break;
        }
      }
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,5,"Out onAUCTION_SEARCH_BY_NOITEMKEY_GA",pNumberOfFound,
                 pOutAuctionItemInfoArray);
    }
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"Out onAUCTION_SEARCH_BY_NOITEMKEY_GA:this is not gold server");
    local_2c = 1;
  }
  return local_2c;
}

// Address: 0x8075ae6
// Name: HandlerFor_GA_::onAUCTION_MY_REGISTED_ITEM_INFO_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1324
// Evidence: ev_a49e38ad57192b00c4db814623ff6e1d8d76e215efee4fdc7c0d94f5b066a71c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_MY_REGISTED_ITEM_INFO_GA(HandlerFor_GA_ * this,
   CMsgCell * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_MY_REGISTED_ITEM_INFO_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  int iVar1;
  ulong itemId;
  undefined4 uVar2;
  MyRegistedItemInfo *pMVar3;
  bool bVar4;
  TraceLog *pTVar5;
  DWORD DVar6;
  Auction *pAVar7;
  char *pcVar8;
  PAY_TYPE PVar9;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_MY_REGISTED_ITEM_INFO_AG local_e02;
  int local_30;
  int local_2c;
  LPPACKET_HEADER local_28;
  Message *local_24;
  CMsgCell *local_20;
  int local_1c;
  STItemInfo *local_18;
  uint local_14;
  int local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_MY_REGISTED_ITEM_INFO_AG packet@[???]
                       Unresolved local var: int packet_array_size@[???]
                       Unresolved local var: LPPCK_AUCTION_MY_REGISTED_ITEM_INFO_GA pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_2c = 0;
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar5,5,"In  onAUCTION_MY_REGISTED_ITEM_INFO_GA");
  bVar4 = IsGoldServer(this);
  if (bVar4) {
    PCK_AUCTION_MY_REGISTED_ITEM_INFO_AG::PCK_AUCTION_MY_REGISTED_ITEM_INFO_AG(&local_e02);
    local_30 = 0x1e;
    local_28 = nsl::CMsgCell::GetPacket(pCell);
    iVar1 = *(int *)((int)&local_28[1].sLength + 2);
    pAVar7 = G_Auction();
    pcVar8 = (char *)local_e02.my_registed_item_info;
    local_2c = Auction::GetMyRegistedItemInfo(pAVar7,iVar1,&local_30,(MyRegistedItemInfo *)pcVar8);
    if (local_2c == 0) {
      local_e02.char_idx = *(int *)(local_28 + 1);
      local_e02.owner_id = *(int *)((int)&local_28[1].sLength + 2);
      pAVar7 = G_Auction();
      PVar9 = Auction::GetPayType(pAVar7);
      local_e02.pay_type = (uchar)PVar9;
      local_e02.item_num = (uchar)local_30;
                    /* Unresolved local var: int i@[???] */
      for (local_1c = 0; local_1c < (int)(uint)local_e02.item_num; local_1c = local_1c + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_e02.my_registed_item_info[local_1c].item_info.item_id;
        pAVar7 = G_Auction();
        local_18 = Auction::GetItemInfo(pAVar7,itemId);
        if (local_18 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_14 = (uint)local_18->category_;
          pAVar7 = G_Auction();
          bVar4 = Auction::IsAvatarCategory(pAVar7,local_14);
          if (bVar4) {
            pMVar3 = local_e02.my_registed_item_info + local_1c;
            iVar1 = local_e02.my_registed_item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar7,iVar1,&pMVar3->emblem_info);
            pMVar3 = local_e02.my_registed_item_info + local_1c;
            iVar1 = local_e02.my_registed_item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarExpansionInfo(pAVar7,iVar1,&pMVar3->expansion);
            local_e02.my_registed_item_info[local_1c].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize(&local_e02.super_PACKET_HEADER,(0x1e - local_30) * -0x75 + 0xdd2);
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_24 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_20 = nsl::Message::getCellFromMessage(local_24);
      nsl::CMsgCell::operator<<(local_20,&local_e02.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_20);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
                    /* Unresolved local var: int i@[???] */
      for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
        if (gmList[local_10] == *(int *)((int)&local_28[1].sLength + 2)) {
          uVar2 = *(undefined4 *)((int)&local_28[1].sLength + 2);
          pTVar5 = nsl::G_TraceLog();
          pcVar8 = "ACK MY_REGISTED_ITEM_INFO_GA";
          nsl::TraceLog::sysLog
                    (pTVar5,5,"Trace Auction Delay, %s(%d)","ACK MY_REGISTED_ITEM_INFO_GA",uVar2);
          break;
        }
      }
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_MY_REGISTED_ITEM_INFO_GA",pcVar8);
      DVar6 = 0;
    }
    else {
      pcVar8 = nsl::GetErrorStr(local_2c);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_MY_REGISTED_ITEM_INFO_GA, %s",pcVar8);
      DVar6 = 0;
    }
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"Out onAUCTION_MY_REGISTED_ITEM_INFO_GA:this is not gold server")
    ;
    DVar6 = 1;
  }
  return DVar6;
}

// Address: 0x8075e50
// Name: HandlerFor_GA_::onAUCTION_MY_BIDDING_INFO_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1410
// Evidence: ev_1f61c80ed0671e98ce55a9637d58f9e1b793a48f3cba7130bb8826f679a7ff26
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_MY_BIDDING_INFO_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_MY_BIDDING_INFO_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  int iVar1;
  ulong itemId;
  undefined4 uVar2;
  MyBiddingItemInfo *pMVar3;
  bool bVar4;
  TraceLog *pTVar5;
  DWORD DVar6;
  Auction *pAVar7;
  char *pcVar8;
  PAY_TYPE PVar9;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_MY_BIDDING_INFO_AG local_1d99;
  int local_30;
  int local_2c;
  LPPACKET_HEADER local_28;
  Message *local_24;
  CMsgCell *local_20;
  int local_1c;
  STItemInfo *local_18;
  uint local_14;
  int local_10;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: PCK_AUCTION_MY_BIDDING_INFO_AG packet@[???]
                       Unresolved local var: int packet_array_size@[???]
                       Unresolved local var: LPPCK_AUCTION_MY_BIDDING_INFO_GA pPck@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  local_2c = 0;
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar5,5,"In  onAUCTION_MY_BIDDING_INFO_GA");
  bVar4 = IsGoldServer(this);
  if (bVar4) {
    PCK_AUCTION_MY_BIDDING_INFO_AG::PCK_AUCTION_MY_BIDDING_INFO_AG(&local_1d99);
    local_30 = 0x3c;
    local_28 = nsl::CMsgCell::GetPacket(pCell);
    iVar1 = *(int *)((int)&local_28[1].sLength + 2);
    pAVar7 = G_Auction();
    pcVar8 = (char *)local_1d99.my_bidding_item_info;
    local_2c = Auction::GetMyBiddingInfo(pAVar7,iVar1,&local_30,(MyBiddingItemInfo *)pcVar8);
    if (local_2c == 0) {
      local_1d99.char_idx = *(int *)(local_28 + 1);
      local_1d99.buyer_id = *(int *)((int)&local_28[1].sLength + 2);
      pAVar7 = G_Auction();
      PVar9 = Auction::GetPayType(pAVar7);
      local_1d99.pay_type = (uchar)PVar9;
      local_1d99.item_num = (ushort)local_30;
                    /* Unresolved local var: int i@[???] */
      for (local_1c = 0; local_1c < (int)(uint)local_1d99.item_num; local_1c = local_1c + 1) {
                    /* Unresolved local var: STItemInfo * pItemInfo@[???] */
        itemId = local_1d99.my_bidding_item_info[local_1c].item_info.item_id;
        pAVar7 = G_Auction();
        local_18 = Auction::GetItemInfo(pAVar7,itemId);
        if (local_18 != (STItemInfo *)0x0) {
                    /* Unresolved local var: int item_category@[???] */
          local_14 = (uint)local_18->category_;
          pAVar7 = G_Auction();
          bVar4 = Auction::IsAvatarCategory(pAVar7,local_14);
          if (bVar4) {
            pMVar3 = local_1d99.my_bidding_item_info + local_1c;
            iVar1 = local_1d99.my_bidding_item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarEmblemInfo(pAVar7,iVar1,&pMVar3->emblem_info);
            pMVar3 = local_1d99.my_bidding_item_info + local_1c;
            iVar1 = local_1d99.my_bidding_item_info[local_1c].item_info.add_info;
            pAVar7 = G_Auction();
            Auction::GetAvatarExpansionInfo(pAVar7,iVar1,&pMVar3->expansion);
            local_1d99.my_bidding_item_info[local_1c].item_info.add_info = 0;
          }
        }
      }
      nsl::PACKET_HEADER::setSize
                (&local_1d99.super_PACKET_HEADER,(0x3c - local_30) * -0x7d + 0x1d69);
      this_00 = nsl::DataPools::getCommonDataPool
                          (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_24 = nsl::CommonDataPool::getSendMessage(this_00,u);
      local_20 = nsl::Message::getCellFromMessage(local_24);
      nsl::CMsgCell::operator<<(local_20,&local_1d99.super_PACKET_HEADER);
      nsl::CMsgCell::PAD(local_20);
      nsl::TCPSendThread::PushSendMsg
                ((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
                    /* Unresolved local var: int i@[???] */
      for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
        if (gmList[local_10] == *(int *)((int)&local_28[1].sLength + 2)) {
          uVar2 = *(undefined4 *)((int)&local_28[1].sLength + 2);
          pTVar5 = nsl::G_TraceLog();
          pcVar8 = "ACK MY_BIDDING_INFO_GA";
          nsl::TraceLog::sysLog
                    (pTVar5,5,"Trace Auction Delay, %s(%d)","ACK MY_BIDDING_INFO_GA",uVar2);
          break;
        }
      }
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_MY_BIDDING_INFO_GA",pcVar8);
      DVar6 = 0;
    }
    else {
      pcVar8 = nsl::GetErrorStr(local_2c);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,5,"Out onAUCTION_MY_BIDDING_INFO_GA, %s",pcVar8);
      DVar6 = 0;
    }
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"Out onAUCTION_MY_BIDDING_INFO_GA:this is not gold server");
    DVar6 = 1;
  }
  return DVar6;
}

// Address: 0x80761ba
// Name: HandlerFor_GA_::onAUCTION_MY_AUCTION_HISTORY_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1489
// Evidence: ev_3913efbeaba364b00cdcd98cf1a5b631c7c25a980f510bd45cd324fdf20a9c0e
/* DWARF original prototype: DWORD onAUCTION_MY_AUCTION_HISTORY_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_MY_AUCTION_HISTORY_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_MY_AUCTION_HISTORY_GA");
  bVar1 = IsGoldServer(this);
  if (bVar1) {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_MY_AUCTION_HISTORY_GA");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out onAUCTION_MY_AUCTION_HISTORY_GA:this is not gold server");
  }
  return (uint)!bVar1;
}

// Address: 0x8076238
// Name: HandlerFor_GA_::onAUCTION_OPEN_PRIVATE_STORE_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1506
// Evidence: ev_dff8b6e54fa1c75c24116871ce465a3b082aaa1bfbcd64608fe2a76a3c5a6dca
/* DWARF original prototype: DWORD onAUCTION_OPEN_PRIVATE_STORE_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_OPEN_PRIVATE_STORE_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  int characterNum;
  memberIdentificationNumber_t mid;
  bool bVar1;
  TraceLog *pTVar2;
  LPPACKET_HEADER pPVar3;
  Auction *this_00;
  
                    /* Unresolved local var: LPPCK_AUCTION_OPEN_PRIVATE_STORE_GA pPck@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_OPEN_PRIVATE_STORE_GA");
  bVar1 = IsGoldServer(this);
  if (bVar1) {
    pPVar3 = nsl::CMsgCell::GetPacket(pCell);
    characterNum = *(int *)((int)&pPVar3[1].sLength + 2);
    mid = *(memberIdentificationNumber_t *)(pPVar3 + 1);
    this_00 = G_Auction();
    Auction::OpenPrivateStore(this_00,mid,characterNum,(int *)((int)&pPVar3[1].check_sum + 2));
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_OPEN_PRIVATE_STORE_GA");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out onAUCTION_OPEN_PRIVATE_STORE_GA:this is not gold server");
  }
  return (uint)!bVar1;
}

// Address: 0x80762f8
// Name: HandlerFor_GA_::onAUCTION_CLOSE_PRIVATE_STORE_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1527
// Evidence: ev_3f8c48eb4e6089e9913a3deca5482766d9cd1f1e1daaaab87d85fc235a5e615d
/* DWARF original prototype: DWORD onAUCTION_CLOSE_PRIVATE_STORE_GA(HandlerFor_GA_ * this, CMsgCell
   * pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_CLOSE_PRIVATE_STORE_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  memberIdentificationNumber_t mid;
  bool bVar1;
  TraceLog *pTVar2;
  LPPACKET_HEADER pPVar3;
  Auction *this_00;
  
                    /* Unresolved local var: LPPCK_AUCTION_CLOSE_PRIVATE_STORE_GA pPck@[???]
                       Unresolved local var: memberIdentificationNumber_t mId@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_CLOSE_PRIVATE_STORE_GA");
  bVar1 = IsGoldServer(this);
  if (bVar1) {
    pPVar3 = nsl::CMsgCell::GetPacket(pCell);
    mid = *(memberIdentificationNumber_t *)(pPVar3 + 1);
    this_00 = G_Auction();
    Auction::ClosePrivateStore(this_00,mid);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_CLOSE_PRIVATE_STORE_GA");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out onAUCTION_CLOSE_PRIVATE_STORE_GA:this is not gold server");
  }
  return (uint)!bVar1;
}

// Address: 0x80763a8
// Name: HandlerFor_GA_::onAUCTION_CHECK_AUCION_READY_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1550
// Evidence: ev_09ee02d003ae0a1dcb42e96b1737e8cc4d1f16a8ada9609794d798b0971db842
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_CHECK_AUCION_READY_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_CHECK_AUCION_READY_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  bool bVar1;
  TraceLog *pTVar2;
  Zone *pZVar3;
  CommonDataPool *this_00;
  int in_GS_OFFSET;
  PCK_AUCTION_CHECK_AUCTION_READY_AG local_2b;
  GSArea *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: PCK_AUCTION_CHECK_AUCTION_READY_AG packet@[???]
                       Unresolved local var: GSArea * pArea@[???]
                       Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,5,"In  onAUCTION_CHECK_AUCION_READY_GA");
  bVar1 = IsGoldServer(this);
  if (bVar1) {
    PCK_AUCTION_CHECK_AUCTION_READY_AG::PCK_AUCTION_CHECK_AUCTION_READY_AG(&local_2b);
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
    nsl::TraceLog::sysLog(pTVar2,5,"Out onAUCTION_CHECK_AUCION_READY_GA");
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,7,"Out onAUCTION_CHECK_AUCION_READY_GA:this is not gold server");
  }
  return (uint)!bVar1;
}

// Address: 0x80764c6
// Name: HandlerFor_GA_::onAUCTION_BUY_ITEM_APIECE_GA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1624
// Evidence: ev_0644a39a3068f869c7d06f981a194263095dbff4fa99ae9f2a489fa8fdb279d7
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_BUY_ITEM_APIECE_GA(HandlerFor_GA_ * this, CMsgCell *
   pCell, TCPUser * u) */

DWORD __thiscall
HandlerFor_GA_::onAUCTION_BUY_ITEM_APIECE_GA(HandlerFor_GA_ *this,CMsgCell *pCell,TCPUser *u)

{
  uint uVar1;
  undefined4 uVar2;
  undefined4 uVar3;
  undefined4 uVar4;
  undefined4 uVar5;
  ulong itemId;
  int buyerId;
  __int64 auctionId;
  TraceLog *pTVar6;
  StatisticsCollector *pSVar7;
  Auction *pAVar8;
  Script *this_00;
  int iVar9;
  NSLDBThread *pNVar10;
  char *pcVar11;
  CommonDataPool *pCVar12;
  int in_GS_OFFSET;
  PCK_AUCTION_LOG_MESSAGE_AG local_97;
  PCK_AUCTION_BUY_ITEM_APIECE_AG local_60;
  int local_38;
  LPPACKET_HEADER local_34;
  AuctionDictionaryData *local_30;
  Message *local_2c;
  CMsgCell *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: LPPCK_AUCTION_BUY_ITEM_APIECE_GA pPck@[???]
                       Unresolved local var: PCK_AUCTION_BUY_ITEM_APIECE_AG packet@[???]
                       Unresolved local var: PCK_AUCTION_LOG_MESSAGE_AG log_packet@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_data@[???] */
  local_38 = 0;
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar6,5,"In  onAUCTION_BUY_ITEM_APIECE_GA");
  pSVar7 = G_StatisticsCollector();
  StatisticsCollector::IncTryCnt(pSVar7,2);
  local_34 = nsl::CMsgCell::GetPacket(pCell);
  uVar1 = local_34[2].sLength;
  uVar2 = *(undefined4 *)((int)&local_34[1].sequence + 2);
  uVar3 = *(undefined4 *)((int)&local_34[1].ack + 2);
  uVar4 = *(undefined4 *)((int)&local_34[1].check_sum + 2);
  uVar5 = *(undefined4 *)((int)&local_34[1].sLength + 2);
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (pTVar6,5,
             "onAUCTION_BUY_ITEM_APIECE_GA(), before Bidding(), b_id : %d , price : %d, au_id : %llu, count : %d"
             ,uVar5,uVar4,uVar2,uVar3,uVar1);
  PCK_AUCTION_BUY_ITEM_APIECE_AG::PCK_AUCTION_BUY_ITEM_APIECE_AG(&local_60);
  local_60.char_idx = *(int *)(local_34 + 1);
  local_60.buyer_id = *(int *)((int)&local_34[1].sLength + 2);
  local_60.auction_id._4_4_ = *(undefined4 *)((int)&local_34[1].ack + 2);
  local_60.auction_id._0_4_ = *(undefined4 *)((int)&local_34[1].sequence + 2);
  local_60.price = *(int *)((int)&local_34[1].check_sum + 2);
  local_60.bidding_result = '\x01';
  PCK_AUCTION_LOG_MESSAGE_AG::PCK_AUCTION_LOG_MESSAGE_AG(&local_97);
  local_97.char_idx = *(int *)(local_34 + 1);
  local_97.auction_log_type = '\x04';
  local_97.price = *(int *)((int)&local_34[1].check_sum + 2);
  local_97.auction_id._4_4_ = *(undefined4 *)((int)&local_34[1].ack + 2);
  local_97.auction_id._0_4_ = *(undefined4 *)((int)&local_34[1].sequence + 2);
  local_97.add_info = local_34[2].sLength;
  itemId = *(ulong *)((int)&local_34[1].sequence + 2);
  pAVar8 = G_Auction();
  local_30 = Auction::GetAuctionDicData(pAVar8,itemId);
  if (local_30 != (AuctionDictionaryData *)0x0) {
    local_97.character_id = local_30->owner_id;
    local_97.item_id = (local_30->item_info).item_id;
    local_97.uniItemAttr = *(uchar *)&(local_30->item_info).field_2;
  }
  this_00 = nsl::G_Script();
  iVar9 = nsl::Script::findIntValue(this_00,1,0xd);
  pNVar10 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  if (pNVar10->mQueueSize < iVar9) {
    uVar1 = local_34[2].sLength;
    iVar9 = *(int *)((int)&local_34[1].check_sum + 2);
    buyerId = *(int *)((int)&local_34[1].sLength + 2);
    auctionId = *(__int64 *)((int)&local_34[1].sequence + 2);
    pAVar8 = G_Auction();
    local_38 = Auction::BuyItemApiece(pAVar8,auctionId,buyerId,iVar9,uVar1);
  }
  else {
    local_38 = 0x31;
  }
  if (local_38 != 0) {
    local_60.bidding_result = '\0';
    local_97.auction_log_type = '\x03';
    pcVar11 = nsl::GetErrorStr(local_38);
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar6,5,"onAUCTION_BIDDING_GA, G_Auction()->Bidding() %s",pcVar11);
    pSVar7 = G_StatisticsCollector();
    StatisticsCollector::IncFailCnt(pSVar7,2,local_38);
    pAVar8 = G_Auction();
    iVar9 = Auction::TransErrToReason(pAVar8,local_38);
    local_60.result_because = (uchar)iVar9;
  }
                    /* Unresolved local var: Message * newMsg@[???]
                       Unresolved local var: CMsgCell * newCell@[???] */
  pCVar12 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_2c = nsl::CommonDataPool::getSendMessage(pCVar12,u);
  local_28 = nsl::Message::getCellFromMessage(local_2c);
  nsl::CMsgCell::operator<<(local_28,&local_97.super_PACKET_HEADER);
  nsl::CMsgCell::PAD(local_28);
  nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_2c);
                    /* Unresolved local var: Message * msg@[???]
                       Unresolved local var: CMsgCell * cell@[???] */
  pCVar12 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_24 = nsl::CommonDataPool::getSendMessage(pCVar12,u);
  local_20 = nsl::Message::getCellFromMessage(local_24);
  nsl::CMsgCell::operator<<(local_20,&local_60.super_PACKET_HEADER);
  nsl::CMsgCell::PAD(local_20);
  nsl::TCPSendThread::PushSendMsg((this->super_INetWorkHandler).super_IHandler.sendTCP_,local_24);
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar6,5,"Out onAUCTION_BUY_ITEM_APIECE_GA");
  return 0;
}

// Address: 0x8076856
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1745
// Evidence: ev_783f73f5ce5da5307f927cf8502eb8d0c9e4d6dff84855fa2d13593d7bdfb783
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

// Address: 0x80769cf
// Name: _GLOBAL__I__ZN14HandlerFor_GA_19onAUCTION_REGIST_GAEPN3nsl8CMsgCellEPNS0_7TCPUserE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_GA_.cpp:1745
// Evidence: ev_a3b9ff9061f47cc72cc8836b962e0917b8b2da5d724bc2569ca971d8c912d714
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN14HandlerFor_GA_19onAUCTION_REGIST_GAEPN3nsl8CMsgCellEPNS0_7TCPUserE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

