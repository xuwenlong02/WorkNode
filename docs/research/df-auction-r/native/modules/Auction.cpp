/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8059e0c
// Name: Auction::GetAuctionServerName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:24
// Evidence: ev_1e7218b38a98294f6059feda7ef98b24f7880ee5ff52b3ecf347b2cdd62a71eb
char * Auction::GetAuctionServerName(void)

{
  return msAuctionServerName;
}

// Address: 0x8059e16
// Name: Auction::AddItemAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:105
// Evidence: ev_90074023325719915948827aeca42d2de864d0857dde5e27f008eabce6421f7d
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: int AddItemAveragePrice(Auction * this, ulong itemId, uchar
   itemUpgradeValue, int price, uint real_pur_cnt, ROI_AverageKey * _roi_average_key, uchar
   itemRefineValue, bool loadFromDb) */

int __thiscall
Auction::AddItemAveragePrice
          (Auction *this,ulong itemId,uchar itemUpgradeValue,int price,uint real_pur_cnt,
          ROI_AverageKey *_roi_average_key,uchar itemRefineValue,bool loadFromDb)

{
  bool bVar1;
  char *pcVar2;
  TraceLog *this_00;
  CommonDataPool *pCVar3;
  NSLDBThread *pNVar4;
  uchar uVar5;
  int in_GS_OFFSET;
  undefined3 in_stack_0000001d;
  undefined3 in_stack_00000021;
  tagAUCTION_DB_UPDATE_AVERAGE_PRICE local_a2;
  tagAUCTION_DB_INSERT_AVERAGE_PRICE local_67;
  int local_30;
  bool local_29;
  int local_28;
  STItemInfo *local_24;
  undefined1 local_1d;
  Message *local_1c;
  CMsgCell *local_18;
  Message *local_14;
  CMsgCell *local_10;
  
  bVar1 = loadFromDb;
  uVar5 = itemRefineValue;
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: bool first_add@[???]
                       Unresolved local var: int average_price@[???]
                       Unresolved local var: STItemInfo * pItemInfo@[???] */
  local_28 = 0;
  local_29 = false;
  local_30 = 0;
  local_24 = GetItemInfo(this,itemId);
  if (local_24 != (STItemInfo *)0x0) {
                    /* Unresolved local var: bool is_stack@[???] */
    local_1d = IsStackableCategory(this,local_24->category_);
    local_28 = AuctionDictionary::AddItemAveragePrice
                         (&this->mAuctionDic,itemId,itemUpgradeValue,price,&local_29,&local_30,
                          (bool)local_1d,_roi_average_key,&real_pur_cnt,uVar5);
  }
  if (local_28 == 0) {
    if (!bVar1) {
      if (local_29 == false) {
                    /* Unresolved local var: DBTR_AUCTION_DB_UPDATE_AVERAGE_PRICE
                       dbtr_update_average_price@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
        tagAUCTION_DB_UPDATE_AVERAGE_PRICE::tagAUCTION_DB_UPDATE_AVERAGE_PRICE(&local_a2);
        local_a2.item_id = itemId;
        local_a2.average_price = local_30;
        local_a2._roi_average_key.baseItem_index = _roi_average_key->baseItem_index;
        local_a2._roi_average_key.option_category.field_0._high_category_key._0_4_ =
             *(undefined4 *)&(_roi_average_key->option_category).field_0;
        local_a2._roi_average_key.option_category.field_0._high_category_key._4_4_ =
             *(undefined4 *)((int)&(_roi_average_key->option_category).field_0 + 4);
        local_a2._roi_average_key.option_category.field_1 =
             (_roi_average_key->option_category).field_1;
        local_a2._roi_average_key.field_2.option_index_key._0_4_ =
             *(undefined4 *)&_roi_average_key->field_2;
        local_a2._roi_average_key.field_2.option_index_key._4_4_ =
             *(undefined4 *)((int)&_roi_average_key->field_2 + 4);
        local_a2.purchase_cnt = real_pur_cnt;
        local_a2.upgrade = itemUpgradeValue;
        local_a2.seperate_upgrade = uVar5;
        pCVar3 = nsl::DataPools::getCommonDataPool
                           (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        local_14 = nsl::CommonDataPool::createMessage(pCVar3,3);
        local_10 = nsl::Message::getCellFromMessage(local_14);
        nsl::CMsgCell::operator<<(local_10,&local_a2.super_DBTR_HEADER);
        pNVar4 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
        nsl::NSLDBThread::PushTransaction(pNVar4,local_14);
      }
      else {
                    /* Unresolved local var: DBTR_AUCTION_DB_INSERT_AVERAGE_PRICE
                       dbtr_insert_average_price@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
        tagAUCTION_DB_INSERT_AVERAGE_PRICE::tagAUCTION_DB_INSERT_AVERAGE_PRICE(&local_67);
        local_67.item_id = itemId;
        local_67.average_price = local_30;
        local_67._roi_average_key.baseItem_index = _roi_average_key->baseItem_index;
        local_67._roi_average_key.option_category.field_0._high_category_key._0_4_ =
             *(undefined4 *)&(_roi_average_key->option_category).field_0;
        local_67._roi_average_key.option_category.field_0._high_category_key._4_4_ =
             *(undefined4 *)((int)&(_roi_average_key->option_category).field_0 + 4);
        local_67._roi_average_key.option_category.field_1 =
             (_roi_average_key->option_category).field_1;
        local_67._roi_average_key.field_2.option_index_key._0_4_ =
             *(undefined4 *)&_roi_average_key->field_2;
        local_67._roi_average_key.field_2.option_index_key._4_4_ =
             *(undefined4 *)((int)&_roi_average_key->field_2 + 4);
        local_67.upgrade = itemUpgradeValue;
        local_67.seperate_upgrade = uVar5;
        pCVar3 = nsl::DataPools::getCommonDataPool
                           (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        local_1c = nsl::CommonDataPool::createMessage(pCVar3,3);
        local_18 = nsl::Message::getCellFromMessage(local_1c);
        nsl::CMsgCell::operator<<(local_18,&local_67.super_DBTR_HEADER);
        pNVar4 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
        nsl::NSLDBThread::PushTransaction(pNVar4,local_1c);
      }
    }
    local_28 = 0;
  }
  else {
    pcVar2 = nsl::GetErrorStr(local_28);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (this_00,7,"ERROR: Auction::AddItemAveragePrice(), AddItemAveragePrice, %s",pcVar2);
  }
  return local_28;
}

// Address: 0x805a0f0
// Name: Auction::Set_ROI_Constraint
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:212
// Evidence: ev_1f81d342109bbca8370dd33baa1fb6c0ac2d337536c148f9dec0c8131251aa06
/* DWARF original prototype: int Set_ROI_Constraint(Auction * this, ROI_Average_Constraint *
   _roi_average_constraint) */

int __thiscall
Auction::Set_ROI_Constraint(Auction *this,ROI_Average_Constraint *_roi_average_constraint)

{
  int iVar1;
  
                    /* Unresolved local var: int return_code@[???] */
  iVar1 = AuctionDictionary::dic_Set_ROI_Constraint(&this->mAuctionDic,_roi_average_constraint);
  return iVar1;
}

// Address: 0x805a11a
// Name: Auction::GetAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:227
// Evidence: ev_30801aed72cc0bd26e5cbdbcc2ca2385f1ae3cb90ae2fd3c90288528b53c8327
/* DWARF original prototype: int GetAveragePrice(Auction * this, ulong itemId, uchar
   itemUpgradeValue, ROI_AverageKey * _roi_average_key, uchar itemRefineValue, int *
   pOutAveragePrice) */

int __thiscall
Auction::GetAveragePrice
          (Auction *this,ulong itemId,uchar itemUpgradeValue,ROI_AverageKey *_roi_average_key,
          uchar itemRefineValue,int *pOutAveragePrice)

{
  int error_no;
  char *pcVar1;
  TraceLog *this_00;
  
                    /* Unresolved local var: int return_code@[???] */
  error_no = AuctionDictionary::GetAveragePrice
                       (&this->mAuctionDic,itemId,itemUpgradeValue,_roi_average_key,itemRefineValue,
                        pOutAveragePrice);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar1 = nsl::GetErrorStr(error_no);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (this_00,7,"ERROR: Auction::GetAveragePrice(), GetItemAveragePrice, %s",pcVar1);
  }
  return error_no;
}

// Address: 0x805a1ae
// Name: Auction::RegistItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:269
// Evidence: ev_998dbf31934684c7d4e174e3761893ca8a7ba49160a9b92ea0ba5b7fd2087e80
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: int RegistItem(Auction * this, int ownerId, char * ownerName, char
   userType, int price, int instantPrice, uint black_point, int unitPrice, ROI_Category *
   _roi_category_key, char * owner_nexon_id, DnfItemInfo itemInfo, __int64 * auctionId, long
   expireTime, int buyerId, char * buyerName, bool isLoad) */

int __thiscall
Auction::RegistItem(Auction *this,int ownerId,char *ownerName,char userType,int price,
                   int instantPrice,uint black_point,int unitPrice,ROI_Category *_roi_category_key,
                   char *owner_nexon_id,DnfItemInfo itemInfo,__int64 *auctionId,long expireTime,
                   int buyerId,char *buyerName,bool isLoad)

{
  bool bVar1;
  undefined4 uVar2;
  uchar itemUpgradeValue;
  STItemInfo *pSVar3;
  PAY_TYPE PVar4;
  ulong itemId;
  TraceLog *pTVar5;
  int iVar6;
  size_t sVar7;
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  __int64 _Var8;
  undefined3 in_stack_00000075;
  tagAUCTION_DB_REGIST_ITEM local_10d;
  int local_58;
  ROI_AverageKey local_54;
  int local_3c;
  int local_38;
  EnumAuctionItemType local_34;
  char local_2f;
  char local_2e;
  undefined1 local_2d;
  double local_2c;
  Message *local_24;
  CMsgCell *local_20;
  
  bVar1 = isLoad;
                    /* Unresolved local var: int return_code@[???]
                       Unresolved local var: int now_registed_item_num@[???]
                       Unresolved local var: EnumAuctionItemType item_type@[???]
                       Unresolved local var: bool is_available_item@[???]
                       Unresolved local var: bool db_loaded@[???] */
  local_3c = 0;
  local_38 = 0;
  pSVar3 = GetItemInfo(this,itemInfo.item_id);
  if (pSVar3 == (STItemInfo *)0x0) {
    local_3c = 0;
  }
  else {
    PVar4 = GetPayType(this);
    if ((PVar4 != PAY_TYPE_POINT) || (bVar1)) {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
    if (bVar1) {
                    /* Unresolved local var: ROI_AverageKey roiAverageKey@[???]
                       Unresolved local var: char itemRefineValue@[???]
                       Unresolved local var: int AvePrice@[???] */
      ROI_AverageKey::ROI_AverageKey(&local_54);
      local_2d = 0;
      local_58 = 0;
      itemUpgradeValue = DnfItemInfo::GetUpgradeValue(&itemInfo);
      itemId = DnfItemInfo::GetItemId(&itemInfo);
      GetAveragePrice(this,itemId,itemUpgradeValue,&local_54,'\0',&local_58);
                    /* Unresolved local var: double PriceRate@[???] */
      if (((local_58 != -1) && (local_58 != 0)) &&
         (local_2c = (double)instantPrice / (double)local_58, local_2c < 0.5)) {
        return 0x37;
      }
    }
    local_34 = CheckItemType(this,CONCAT13(itemInfo.item_id._3_1_,(undefined3)itemInfo.item_id));
    local_2f = '\x01';
    if (local_34 == AUCTION_ITEM_TYPE_CREATURE) {
      local_2f = RegistChkMapForAvatarCreature
                           (this,false,
                            CONCAT22(itemInfo.add_info._2_2_,(undefined2)itemInfo.add_info));
    }
    else if (local_34 == AUCTION_ITEM_TYPE_AVATAR) {
      local_2f = RegistChkMapForAvatarCreature
                           (this,true,
                            CONCAT22(itemInfo.add_info._2_2_,(undefined2)itemInfo.add_info));
    }
    else if (local_34 != AUCTION_ITEM_TYPE_PLAIN) {
      local_2f = '\0';
      uVar2 = CONCAT13(itemInfo.item_id._3_1_,(undefined3)itemInfo.item_id);
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar5,7,"ERROR: Auction::RegistItem(), item_type check unknown, item_id : %d",
                 uVar2);
    }
    if (local_2f == '\x01') {
      local_38 = GetNowRegistedItemNum(this,ownerId);
      if (userType == '\x01') {
        if (0x1d < local_38) {
          return 0x1e;
        }
      }
      else if (9 < local_38) {
        return 0x1e;
      }
      local_2e = '\0';
      if ((int)*auctionId == 0 && *(int *)((int)auctionId + 4) == 0) {
        _Var8 = getNextAuctionId(this);
        *auctionId = _Var8;
      }
      else {
        local_2e = '\x01';
        checkMaxAuctionId(this,*auctionId);
      }
      if (expireTime == 0) {
        time(&expireTime);
        if (ownerId == -1) {
          expireTime = this->mSYSTEM_AUCTION_EXPIRE_TIME + expireTime;
        }
        else {
          sVar7 = strlen(ownerName);
          if ((sVar7 == 0xc) && (iVar6 = strcmp(ownerName,&DAT_081521e4), iVar6 == 0)) {
            expireTime = this->mSYSTEM_AUCTION_EXPIRE_TIME + expireTime;
            ownerId = -1;
          }
          else {
            expireTime = this->mAUCTION_EXPIRE_TIME + expireTime;
          }
        }
      }
      local_3c = AuctionDictionary::RegistItem
                           (&this->mAuctionDic,*auctionId,ownerId,ownerName,price,instantPrice,
                            black_point,unitPrice,&itemInfo,expireTime,buyerId,buyerName,
                            _roi_category_key,userType,owner_nexon_id);
      if (local_3c == 0) {
        if (local_2e != '\x01') {
                    /* Unresolved local var: DBTR_AUCTION_DB_REGIST_ITEM dbtr_regist_item@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          PrintDnfItemInfo(&itemInfo,this->mpSzBuffer);
          pTVar5 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog
                    (pTVar5,5,
                     "AuctionDictionary::RegistItem(), before DB insert, o_id : %d , item : %s",
                     ownerId,this->mpSzBuffer);
          tagAUCTION_DB_REGIST_ITEM::tagAUCTION_DB_REGIST_ITEM(&local_10d);
          local_10d.auction_id._4_4_ = *(undefined4 *)((int)auctionId + 4);
          local_10d.auction_id._0_4_ = (undefined4)*auctionId;
          local_10d.expire_time = expireTime;
          local_10d.owner_id = ownerId;
          if (ownerId == -1) {
            strncpy(local_10d.owner_name,SENDER_NPC_NAME,0xd);
          }
          else {
            strncpy(local_10d.owner_name,ownerName,0xc);
          }
          local_10d.buyer_id = -1;
          local_10d.buyer_name[0] = '\0';
          local_10d.price = price;
          local_10d.instant_price = instantPrice;
          local_10d.item_info._0_4_ = itemInfo._0_4_;
          local_10d.item_info.field_2.field_0 = itemInfo.field_2.field_0;
          local_10d.item_info.item_id._3_1_ = itemInfo.item_id._3_1_;
          local_10d.item_info.add_info._0_2_ = (undefined2)itemInfo.add_info;
          local_10d.item_info.endurance = itemInfo.endurance;
          local_10d.item_info.add_info._2_2_ = itemInfo.add_info._2_2_;
          local_10d.item_info.extendInfo = itemInfo.extendInfo;
          local_10d.item_info.abilityType_ = itemInfo.abilityType_;
          local_10d.item_info.abilityValue_ = itemInfo.abilityValue_;
          local_10d.item_info.guid_.data_[0] = itemInfo.guid_.data_[0];
          local_10d.item_info.guid_.data_[1] = itemInfo.guid_.data_[1];
          local_10d.item_info.guid_.data_[2] = itemInfo.guid_.data_[2];
          local_10d.item_info.guid_.data_[3] = itemInfo.guid_.data_[3];
          local_10d.item_info.guid_.data_[4] = itemInfo.guid_.data_[4];
          local_10d.item_info.guid_.data_[5] = itemInfo.guid_.data_[5];
          local_10d.item_info.guid_.data_[6] = itemInfo.guid_.data_[6];
          local_10d.item_info.guid_.data_[7] = itemInfo.guid_.data_[7];
          local_10d.item_info.guid_.data_[8] = itemInfo.guid_.data_[8];
          local_10d.item_info.guid_.data_[9] = itemInfo.guid_.data_[9];
          local_10d.item_info.random_option_.option_[0] = itemInfo.random_option_.option_[0];
          local_10d.item_info.random_option_.option_[1] = itemInfo.random_option_.option_[1];
          local_10d.item_info.random_option_.option_[2].option_index_ =
               itemInfo.random_option_.option_[2].option_index_;
          local_10d.item_info.random_option_.option_[2].first_value_ =
               itemInfo.random_option_.option_[2].first_value_;
          local_10d.item_info.random_option_.option_[2].second_value_ =
               itemInfo.random_option_.option_[2].second_value_;
          local_10d.item_info.random_option_.seed_.field_0 = itemInfo.random_option_.seed_.field_0;
          local_10d.item_info.random_option_.modify_option_.option_index_ =
               itemInfo.random_option_.modify_option_.option_index_;
          local_10d.item_info.random_option_.modify_option_.first_value_ =
               itemInfo.random_option_.modify_option_.first_value_;
          local_10d.item_info.random_option_.modify_option_.second_value_ =
               itemInfo.random_option_.modify_option_.second_value_;
          local_10d.item_info.random_option_.modify_seed_.field_0 =
               itemInfo.random_option_.modify_seed_.field_0;
          local_10d.item_info.separate_info.field_0 = itemInfo.separate_info.field_0;
          local_10d.item_info.reserved_capacity.reserved_1[0] =
               itemInfo.reserved_capacity.reserved_1[0];
          local_10d.item_info.reserved_capacity.reserved_1[1] =
               itemInfo.reserved_capacity.reserved_1[1];
          local_10d.item_info.reserved_capacity.reserved_2 = itemInfo.reserved_capacity.reserved_2;
          local_10d.black_point = black_point;
          local_10d.unit_price = unitPrice;
          local_10d._reg_roi_category_key.field_0._high_category_key._0_4_ =
               *(undefined4 *)&_roi_category_key->field_0;
          local_10d._reg_roi_category_key.field_0._high_category_key._4_4_ =
               *(undefined4 *)((int)&_roi_category_key->field_0 + 4);
          local_10d._reg_roi_category_key.field_1 = _roi_category_key->field_1;
          local_10d.owner_type = userType;
          sVar7 = strlen(owner_nexon_id);
          strncpy(local_10d.owner_nexon_id,owner_nexon_id,sVar7);
          this_00 = nsl::DataPools::getCommonDataPool
                              (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_24 = nsl::CommonDataPool::createMessage(this_00,3);
          local_20 = nsl::Message::getCellFromMessage(local_24);
          nsl::CMsgCell::operator<<(local_20,&local_10d.super_DBTR_HEADER);
          this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(this_01,local_24);
        }
        local_3c = 0;
      }
    }
    else {
      local_3c = 0x23;
    }
  }
  return local_3c;
}

// Address: 0x805a764
// Name: Auction::RegistCancel
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:551
// Evidence: ev_896188b8951c782f836e923bf16a47cf13c86459b517047b18a86cdc6a2f1c60
/* DWARF original prototype: int RegistCancel(Auction * this, int ownerId, __int64 auctionId) */

int __thiscall Auction::RegistCancel(Auction *this,int ownerId,__int64 auctionId)

{
  int error_no;
  char *pcVar1;
  TraceLog *this_00;
  
                    /* Unresolved local var: int return_code@[???] */
  error_no = AuctionDictionary::RegistCancel(&this->mAuctionDic,ownerId,auctionId);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar1 = nsl::GetErrorStr(error_no);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,5,"Auction::RegistCancel(), RegistCancel, %s",pcVar1);
  }
  return error_no;
}

// Address: 0x805a7e8
// Name: Auction::Bidding
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:575
// Evidence: ev_868f914aaf8ec0dcc4be1345cfa2fde8142c45b209605f0eaa74742c051d310b
/* DWARF original prototype: int Bidding(Auction * this, int buyerId, char * buyerName, __int64
   auctionId, int price, char * owner_id, int * charge_point) */

int __thiscall
Auction::Bidding(Auction *this,int buyerId,char *buyerName,__int64 auctionId,int price,
                char *owner_id,int *charge_point)

{
  char *pcVar1;
  TraceLog *pTVar2;
  __int64 local_24 [2];
  int local_10;
  
                    /* Unresolved local var: int return_code@[???] */
  local_10 = 0;
  local_24[0] = auctionId;
  if (price < 1) {
    pcVar1 = nsl::GetErrorStr(0);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,5,"Auction::Bidding(), price, %s",pcVar1);
    local_10 = 0x25;
  }
  else {
    local_10 = AuctionDictionary::Bidding
                         (&this->mAuctionDic,local_24,buyerId,buyerName,price,owner_id,charge_point)
    ;
    if (local_10 != 0) {
      pcVar1 = nsl::GetErrorStr(local_10);
      pTVar2 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar2,5,"Auction::Bidding(), Bidding, %s",pcVar1);
    }
  }
  return local_10;
}

// Address: 0x805a8b6
// Name: Auction::SearchByItemId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:613
// Evidence: ev_8ff0b8ee55c77307fca9175f88e24a07a00415fe180fa6c8b9f485a756bd346a
/* DWARF original prototype: int SearchByItemId(Auction * this, PSearchByItemId pSearchByItemId,
   ulong * pItemIdArray, uint * pTotalNumberOfFound, ushort * pNumberOfFound, AuctionItemInfo *
   pOutAuctionItemInfoArray) */

int __thiscall
Auction::SearchByItemId
          (Auction *this,PSearchByItemId pSearchByItemId,ulong *pItemIdArray,
          uint *pTotalNumberOfFound,ushort *pNumberOfFound,AuctionItemInfo *pOutAuctionItemInfoArray
          )

{
  DWORD error_no;
  char *pcVar1;
  TraceLog *this_00;
  
                    /* Unresolved local var: int result@[???] */
  error_no = Search::FindByItem(&this->mSearch,pSearchByItemId,pItemIdArray,pTotalNumberOfFound,
                                pNumberOfFound,pOutAuctionItemInfoArray);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar1 = nsl::GetErrorStr(error_no);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR: %s, %s","SearchByItemId",pcVar1);
  }
  return error_no;
}

// Address: 0x805a940
// Name: Auction::SearchByCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:640
// Evidence: ev_13b52689bce229d429fdfee9ea3e5660113bf1fd6030a81332f1c4e3c8485698
/* DWARF original prototype: int SearchByCategory(Auction * this, PSearchByCategory
   pSearchByCategory, uint * pTotalNumberOfFound, ushort * pNumberOfFound, AuctionItemInfo *
   pOutAuctionItemInfoArray) */

int __thiscall
Auction::SearchByCategory
          (Auction *this,PSearchByCategory pSearchByCategory,uint *pTotalNumberOfFound,
          ushort *pNumberOfFound,AuctionItemInfo *pOutAuctionItemInfoArray)

{
  byte bVar1;
  ushort uVar2;
  uint uVar3;
  uint uVar4;
  uint uVar5;
  uint uVar6;
  TraceLog *pTVar7;
  DWORD error_no;
  char *pcVar8;
  uint uVar9;
  
                    /* Unresolved local var: int result@[???] */
  uVar9 = pSearchByCategory->startIndex;
  uVar3 = (uint)pSearchByCategory->lvEnd;
  uVar4 = (uint)pSearchByCategory->lvStart;
  uVar5 = (uint)pSearchByCategory->upgradeEnd;
  uVar6 = (uint)pSearchByCategory->upgradeStart;
  bVar1 = pSearchByCategory->rarity;
  uVar2 = pSearchByCategory->category;
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (pTVar7,8,
             "Auction::SearchByCategory, category:%d, rarity:%d, upgrade:%d~%d, lv:%d~%d, start_idx:%d"
             ,(uint)uVar2,(uint)bVar1,uVar6,uVar5,uVar4,uVar3,uVar9);
  error_no = Search::FindByCategory
                       (&this->mSearch,pSearchByCategory,pTotalNumberOfFound,pNumberOfFound,
                        pOutAuctionItemInfoArray);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar8 = nsl::GetErrorStr(error_no);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,7,"ERROR: %s, %s","SearchByCategory",pcVar8,uVar6,uVar5,uVar4,uVar3,uVar9);
  }
  return error_no;
}

// Address: 0x805aa5a
// Name: Auction::GetMyRegistedItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:668
// Evidence: ev_d59ed8504c4e77725dabc4c67cdc03e0355a9d659daa07133d19d507dac5854e
/* DWARF original prototype: int GetMyRegistedItemInfo(Auction * this, int ownerId, int *
   pInOutItemNum, MyRegistedItemInfo * pOutMyRegistedItemInfoArray) */

int __thiscall
Auction::GetMyRegistedItemInfo
          (Auction *this,int ownerId,int *pInOutItemNum,
          MyRegistedItemInfo *pOutMyRegistedItemInfoArray)

{
  int error_no;
  char *pcVar1;
  TraceLog *this_00;
  
                    /* Unresolved local var: int error_code@[???] */
  error_no = AuctionDictionary::GetRegistedItemInfo
                       (&this->mAuctionDic,ownerId,pInOutItemNum,pOutMyRegistedItemInfoArray);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar1 = nsl::GetErrorStr(error_no);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,5,"Auction::GetMyRegistedItemInfo(), %s",pcVar1);
  }
  return error_no;
}

// Address: 0x805aad2
// Name: Auction::GetMyBiddingInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:682
// Evidence: ev_4a5c1f1ff2edb542cd2762835d28ebdbc6e5b29cc2d7d9a88c47b50e6fdcf37b
/* DWARF original prototype: int GetMyBiddingInfo(Auction * this, int buyerId, int * pInOutItemNum,
   MyBiddingItemInfo * pOutMyBiddingItemInfoArray) */

int __thiscall
Auction::GetMyBiddingInfo
          (Auction *this,int buyerId,int *pInOutItemNum,
          MyBiddingItemInfo *pOutMyBiddingItemInfoArray)

{
  int error_no;
  char *pcVar1;
  TraceLog *this_00;
  
                    /* Unresolved local var: int error_code@[???] */
  error_no = AuctionDictionary::GetBiddingInfo
                       (&this->mAuctionDic,buyerId,pInOutItemNum,pOutMyBiddingItemInfoArray);
  if (error_no == 0) {
    error_no = 0;
  }
  else {
    pcVar1 = nsl::GetErrorStr(error_no);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,5,"Auction::GetMyBiddingInfo(), %s",pcVar1);
  }
  return error_no;
}

// Address: 0x805ab4a
// Name: Auction::ProcessMostRecentExpireItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:710
// Evidence: ev_02df617af293112206ea6dca3e5862d22b6301cc3e001344bc0695d277d27577
/* DWARF original prototype: int ProcessMostRecentExpireItem(Auction * this) */

int __thiscall Auction::ProcessMostRecentExpireItem(Auction *this)

{
  char *pcVar1;
  TraceLog *pTVar2;
  bool local_19;
  int local_18;
  uint local_14;
  uint local_10;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: bool one_processing@[???] */
  local_18 = 0;
                    /* Unresolved local var: size_t cnt@[???] */
  local_14 = 0;
  do {
    if (99 < local_14) {
LAB_0805abe5:
                    /* Unresolved local var: size_t cnt@[???] */
      local_10 = 0;
      while( true ) {
        if (2 < local_10) {
          return local_18;
        }
        local_19 = false;
        local_18 = AuctionDictionary::ProcessMostRecentExpireItem(&this->mAuctionDic,&local_19,1);
        if (local_18 != 0) break;
        if (local_19 != true) {
          return 0;
        }
        local_10 = local_10 + 1;
        local_18 = 0;
      }
      if (local_18 == 0x2c) {
        return 0x2c;
      }
      pcVar1 = nsl::GetErrorStr(local_18);
      pTVar2 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar2,7,"ERROR: Auction::ProcessMostRecentExpireItem(ENUM_AUCTION_SYSTEM), %s",
                 pcVar1);
      return local_18;
    }
    local_19 = false;
    local_18 = AuctionDictionary::ProcessMostRecentExpireItem(&this->mAuctionDic,&local_19,0);
    if (local_18 != 0) {
      if (local_18 != 0x2c) {
        pcVar1 = nsl::GetErrorStr(local_18);
        pTVar2 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar2,7,"ERROR: Auction::ProcessMostRecentExpireItem(ENUM_AUCTION_USER), %s",
                   pcVar1);
      }
      goto LAB_0805abe5;
    }
    if (local_19 != true) goto LAB_0805abe5;
    local_14 = local_14 + 1;
  } while( true );
}

// Address: 0x805ac78
// Name: Auction::AddAvatarEmblemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:769
// Evidence: ev_3cb570c2d604fd0a3f5b411c03b517e02bafcd4402c71b607034f1a7a836d1c8
/* DWARF original prototype: int AddAvatarEmblemInfo(Auction * this, int uiId, stAvatarEmblemInfo_t
   * emblemInfo) */

int __thiscall Auction::AddAvatarEmblemInfo(Auction *this,int uiId,stAvatarEmblemInfo_t *emblemInfo)

{
  bool bVar1;
  pair<const_int,_stAvatarEmblemInfo_t*> *ppVar2;
  undefined1 local_30 [12];
  undefined1 local_24 [16];
  pair<int,_stAvatarEmblemInfo_t*> local_14 [2];
  
                    /* Unresolved local var: stAvatarEmblemInfo_t * new_emblem_info@[???]
                       Unresolved local var: EmblemInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::find((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
          *)local_30,(int *)&this->mEmblemInfoMap);
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::end((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
         *)(local_30 + 8));
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator==
                    ((_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> *)local_30,
                     (_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> *)
                     (local_30 + 8));
  if (bVar1) {
    local_30._4_4_ =
         nsl::object_pool_by_boost_pool<stAvatarEmblemInfo_t,_int,_int,_int>::malloc
                   (&this->mEmblemInfoStructPool);
    if ((stAvatarEmblemInfo_t *)local_30._4_4_ == (stAvatarEmblemInfo_t *)0x0) {
      return 9;
    }
    std::make_pair<const_int&,_stAvatarEmblemInfo_t*&>
              (local_14,&uiId,(stAvatarEmblemInfo_t **)(local_30 + 4));
    std::pair<const_int,_stAvatarEmblemInfo_t*>::pair<int,_stAvatarEmblemInfo_t*>
              ((pair<const_int,_stAvatarEmblemInfo_t*> *)(local_24 + 8),local_14);
    std::
    map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
    ::insert((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
              *)local_24,(pair<const_int,_stAvatarEmblemInfo_t*> *)&this->mEmblemInfoMap);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator->
                       ((_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> *)local_30)
    ;
    local_30._4_4_ = ppVar2->second;
  }
  memcpy((void *)local_30._4_4_,emblemInfo,0x1e);
  return 0;
}

// Address: 0x805ad7a
// Name: Auction::SubAvatarEmblemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:793
// Evidence: ev_36aa05fa25f734552e5b8324a087d5f5ad59a466c0ce412120c140a03ac5891d
/* DWARF original prototype: int SubAvatarEmblemInfo(Auction * this, int uiId) */

int __thiscall Auction::SubAvatarEmblemInfo(Auction *this,int uiId)

{
  bool bVar1;
  pair<const_int,_stAvatarEmblemInfo_t*> *ppVar2;
  TraceLog *this_00;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> local_10 [2];
  
                    /* Unresolved local var: EmblemInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::find((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
          *)&local_14,(int *)&this->mEmblemInfoMap);
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::end((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator!=
                    (&local_14,local_10);
  if (!bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR, Try to SubAvatarEmblemInfo(), ui_id = %d",uiId);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator->
                       (&local_14);
    nsl::object_pool_by_boost_pool<stAvatarEmblemInfo_t,_int,_int,_int>::free
              (&this->mEmblemInfoStructPool,ppVar2->second);
    std::
    map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
    ::erase(&this->mEmblemInfoMap,local_14);
  }
  return (uint)!bVar1;
}

// Address: 0x805ae44
// Name: Auction::GetAvatarEmblemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:809
// Evidence: ev_ebda46d684b00dcfd65f2c109795e8e9ccd41fd5e729138498d1731a608cefc6
/* DWARF original prototype: int GetAvatarEmblemInfo(Auction * this, int uiId, stAvatarEmblemInfo_t
   * emblemInfo) */

int __thiscall Auction::GetAvatarEmblemInfo(Auction *this,int uiId,stAvatarEmblemInfo_t *emblemInfo)

{
  bool bVar1;
  pair<const_int,_stAvatarEmblemInfo_t*> *ppVar2;
  TraceLog *this_00;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_> local_10 [2];
  
                    /* Unresolved local var: EmblemInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::find((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
          *)&local_14,(int *)&this->mEmblemInfoMap);
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::end((map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator!=
                    (&local_14,local_10);
  if (!bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR, Try to GetAvatarEmblemInfo(), ui_id = %d",uiId);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>::operator->
                       (&local_14);
    memcpy(emblemInfo,ppVar2->second,0x1e);
  }
  return (uint)!bVar1;
}

// Address: 0x805aef8
// Name: Auction::AddAvatarExpansionInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:826
// Evidence: ev_9be404d9dda01bda56c08f34c2fa0e1ecba9698f64138dbc1aab16a6788d0efe
/* DWARF original prototype: int AddAvatarExpansionInfo(Auction * this, int uiId,
   stAvatarExpansionInfo_t * expansionInfo) */

int __thiscall
Auction::AddAvatarExpansionInfo(Auction *this,int uiId,stAvatarExpansionInfo_t *expansionInfo)

{
  bool bVar1;
  pair<const_int,_stAvatarExpansionInfo_t*> *ppVar2;
  undefined1 local_30 [12];
  undefined1 local_24 [16];
  pair<int,_stAvatarExpansionInfo_t*> local_14 [2];
  
                    /* Unresolved local var: stAvatarExpansionInfo_t * new_expansion_info@[???]
                       Unresolved local var: ExpansionInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::find((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
          *)local_30,(int *)&this->mExpansionInfoMap);
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::end((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
         *)(local_30 + 8));
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator==
                    ((_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> *)local_30,
                     (_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> *)
                     (local_30 + 8));
  if (bVar1) {
    local_30._4_4_ =
         nsl::object_pool_by_boost_pool<stAvatarExpansionInfo_t,_int,_int,_int>::malloc
                   (&this->mExpansionInfoStructPool);
    if ((stAvatarExpansionInfo_t *)local_30._4_4_ == (stAvatarExpansionInfo_t *)0x0) {
      return 9;
    }
    std::make_pair<const_int&,_stAvatarExpansionInfo_t*&>
              (local_14,&uiId,(stAvatarExpansionInfo_t **)(local_30 + 4));
    std::pair<const_int,_stAvatarExpansionInfo_t*>::pair<int,_stAvatarExpansionInfo_t*>
              ((pair<const_int,_stAvatarExpansionInfo_t*> *)(local_24 + 8),local_14);
    std::
    map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
    ::insert((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
              *)local_24,(pair<const_int,_stAvatarExpansionInfo_t*> *)&this->mExpansionInfoMap);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator->
                       ((_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> *)
                        local_30);
    local_30._4_4_ = ppVar2->second;
  }
  memcpy((void *)local_30._4_4_,expansionInfo,4);
  return 0;
}

// Address: 0x805affa
// Name: Auction::SubAvatarExpansionInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:850
// Evidence: ev_de6a1506013e033e060e348b27d960e88ab5f502016654944d9d959587279809
/* DWARF original prototype: int SubAvatarExpansionInfo(Auction * this, int uiId) */

int __thiscall Auction::SubAvatarExpansionInfo(Auction *this,int uiId)

{
  bool bVar1;
  pair<const_int,_stAvatarExpansionInfo_t*> *ppVar2;
  TraceLog *this_00;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> local_10 [2];
  
                    /* Unresolved local var: ExpansionInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::find((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
          *)&local_14,(int *)&this->mExpansionInfoMap);
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::end((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator!=
                    (&local_14,local_10);
  if (!bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR, Try to SubAvatarEmblemInfo(), ui_id = %d",uiId);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator->
                       (&local_14);
    nsl::object_pool_by_boost_pool<stAvatarExpansionInfo_t,_int,_int,_int>::free
              (&this->mExpansionInfoStructPool,ppVar2->second);
    std::
    map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
    ::erase(&this->mExpansionInfoMap,local_14);
  }
  return (uint)!bVar1;
}

// Address: 0x805b0c4
// Name: Auction::GetAvatarExpansionInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:866
// Evidence: ev_dff7b31d30368b90afdf65d257f99fd4da107d62a5f5c2b1b1c994d7de4af3c2
/* DWARF original prototype: int GetAvatarExpansionInfo(Auction * this, int uiId,
   stAvatarExpansionInfo_t * expansionInfo) */

int __thiscall
Auction::GetAvatarExpansionInfo(Auction *this,int uiId,stAvatarExpansionInfo_t *expansionInfo)

{
  bool bVar1;
  pair<const_int,_stAvatarExpansionInfo_t*> *ppVar2;
  TraceLog *this_00;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_> local_10 [2];
  
                    /* Unresolved local var: ExpansionInfoMapIter iter@[???] */
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::find((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
          *)&local_14,(int *)&this->mExpansionInfoMap);
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::end((map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator!=
                    (&local_14,local_10);
  if (!bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR, Try to GetAvatarExpansionInfo(), ui_id = %d",uiId);
  }
  else {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>::operator->
                       (&local_14);
    memcpy(expansionInfo,ppVar2->second,4);
  }
  return (uint)!bVar1;
}

// Address: 0x805b178
// Name: Auction::Auction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:908
// Evidence: ev_8b6c899242eedbb621eede97d930facf6fabbdcce11e0e6b9f29f23425814e05
/* DWARF original prototype: void Auction(Auction * this) */

void __thiscall Auction::Auction(Auction *this)

{
  bool bVar1;
  Script *pSVar2;
  int iVar3;
  char *strIp;
  TraceLog *pTVar4;
  
  this->_vptr_Auction = (_func_int_varargs **)&PTR__Auction_08152fb0;
  nsl::UDPSocket::UDPSocket(&this->mSocketForMonitor);
  *(undefined4 *)&this->mMaxAuctionId = 0;
  *(undefined4 *)((int)&this->mMaxAuctionId + 4) = 0;
  this->mAUCTION_COMMISSION = 5.0;
  this->mAUCTION_VIP_COMMISSION = 3.0;
  this->mAUCTION_PRIVATE_STORE_COMISSION = 3.0;
  this->mAUCTION_EXPIRE_TIME = 0x15180;
  this->mSYSTEM_AUCTION_EXPIRE_TIME = 0x1c20;
                    /* try { // try from 0805b1e9 to 0805b1ed has its CatchHandler @ 0805b5e6 */
  AuctionDictionary::AuctionDictionary(&this->mAuctionDic);
                    /* try { // try from 0805b1f9 to 0805b1fd has its CatchHandler @ 0805b5ce */
  Search::Search(&this->mSearch);
                    /* try { // try from 0805b209 to 0805b20d has its CatchHandler @ 0805b5b4 */
  CNRDItemInfoList::CNRDItemInfoList(&this->mItemInfo);
                    /* try { // try from 0805b219 to 0805b21d has its CatchHandler @ 0805b59a */
  AvatarVariation::AvatarColorInfo::AvatarColorInfo(&this->avatarColorInfo);
                    /* try { // try from 0805b229 to 0805b22d has its CatchHandler @ 0805b580 */
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::map(&this->mIdMap);
                    /* try { // try from 0805b239 to 0805b23d has its CatchHandler @ 0805b566 */
  std::set<int,_std::less<int>,_std::allocator<int>_>::set(&this->mCidSet);
                    /* try { // try from 0805b251 to 0805b255 has its CatchHandler @ 0805b54c */
  nsl::object_pool_by_boost_pool<stAvatarEmblemInfo_t,_int,_int,_int>::object_pool_by_boost_pool
            (&this->mEmblemInfoStructPool,0x20);
                    /* try { // try from 0805b261 to 0805b265 has its CatchHandler @ 0805b532 */
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::map(&this->mEmblemInfoMap);
                    /* try { // try from 0805b279 to 0805b27d has its CatchHandler @ 0805b518 */
  nsl::object_pool_by_boost_pool<stAvatarExpansionInfo_t,_int,_int,_int>::object_pool_by_boost_pool
            (&this->mExpansionInfoStructPool,0x20);
                    /* try { // try from 0805b289 to 0805b28d has its CatchHandler @ 0805b4fe */
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::map(&this->mExpansionInfoMap);
                    /* try { // try from 0805b299 to 0805b29d has its CatchHandler @ 0805b4e4 */
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::map
            (&this->mAvatarDupChkMap);
                    /* try { // try from 0805b2a9 to 0805b2ad has its CatchHandler @ 0805b4ca */
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::map
            (&this->mCreatureDupChkMap);
                    /* Unresolved local var: bool result@[???] */
  (this->mAuctionDic).mpAuction = this;
  memset(this->mpSzBuffer,0,0x1000);
  (this->mSearch).mpAuction = this;
                    /* try { // try from 0805b2ec to 0805b4aa has its CatchHandler @ 0805b4b0 */
  nsl::UDPSocket::open(&this->mSocketForMonitor);
  pSVar2 = nsl::G_Script();
  iVar3 = nsl::Script::findIntValue(pSVar2,0,5);
  pSVar2 = nsl::G_Script();
  strIp = nsl::Script::findCharValue(pSVar2,0,3);
  nsl::UDPSocket::bind(&this->mSocketForMonitor,strIp,(ushort)iVar3);
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"load item info");
  CodePage::initCodePage();
  bVar1 = CNRDItemInfoList::Load(&this->mItemInfo,"./iteminfo.dat",CodePage::script2Database);
  if (!bVar1) {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"fail to load item info");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"successfully load item info");
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"load avatar variation");
  bVar1 = AvatarVariation::importAvatarColorVariation(&this->avatarColorInfo);
  if (!bVar1) {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"fail to load avatar variation");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"successfully load avatar variation");
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::clear
            (&this->mAvatarDupChkMap);
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::clear
            (&this->mCreatureDupChkMap);
  SetPayType(this,PAY_TYPE_GOLD);
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,5,"Setting PayType : Gold");
  return;
}

// Address: 0x805b60c
// Name: Auction::~Auction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:988
// Evidence: ev_fb437129e538de2a56d90ac134143a975619ca71eb484a19dfbb515fe1d5df74
/* WARNING: Removing unreachable block (ram,0x0805b88e) */
/* DWARF original prototype: void ~Auction(Auction * this, int __in_chrg) */

void __thiscall Auction::~Auction(Auction *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_Auction = (_func_int_varargs **)&PTR__Auction_08152fb0;
                    /* try { // try from 0805b626 to 0805b64a has its CatchHandler @ 0805b64d */
  nsl::UDPSocket::close(&this->mSocketForMonitor);
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::clear
            (&this->mAvatarDupChkMap);
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::clear
            (&this->mCreatureDupChkMap);
                    /* try { // try from 0805b672 to 0805b676 has its CatchHandler @ 0805b679 */
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::~map
            (&this->mCreatureDupChkMap,in_stack_ffffffe8);
                    /* try { // try from 0805b69e to 0805b6a2 has its CatchHandler @ 0805b6a5 */
  std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::~map
            (&this->mAvatarDupChkMap,in_stack_ffffffe8);
                    /* try { // try from 0805b6ca to 0805b6ce has its CatchHandler @ 0805b6d1 */
  std::
  map<int,_stAvatarExpansionInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarExpansionInfo_t*>_>_>
  ::~map(&this->mExpansionInfoMap,in_stack_ffffffe8);
                    /* try { // try from 0805b6f6 to 0805b6fa has its CatchHandler @ 0805b6fd */
  nsl::object_pool_by_boost_pool<stAvatarExpansionInfo_t,_int,_int,_int>::~object_pool_by_boost_pool
            (&this->mExpansionInfoStructPool,in_stack_ffffffe8);
                    /* try { // try from 0805b722 to 0805b726 has its CatchHandler @ 0805b729 */
  std::
  map<int,_stAvatarEmblemInfo_t*,_std::less<int>,_std::allocator<std::pair<const_int,_stAvatarEmblemInfo_t*>_>_>
  ::~map(&this->mEmblemInfoMap,in_stack_ffffffe8);
                    /* try { // try from 0805b74e to 0805b752 has its CatchHandler @ 0805b755 */
  nsl::object_pool_by_boost_pool<stAvatarEmblemInfo_t,_int,_int,_int>::~object_pool_by_boost_pool
            (&this->mEmblemInfoStructPool,in_stack_ffffffe8);
                    /* try { // try from 0805b77a to 0805b77e has its CatchHandler @ 0805b781 */
  std::set<int,_std::less<int>,_std::allocator<int>_>::~set(&this->mCidSet,in_stack_ffffffe8);
                    /* try { // try from 0805b7a6 to 0805b7aa has its CatchHandler @ 0805b7ad */
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::~map(&this->mIdMap,in_stack_ffffffe8);
                    /* try { // try from 0805b7d2 to 0805b7d6 has its CatchHandler @ 0805b7d9 */
  AvatarVariation::AvatarColorInfo::~AvatarColorInfo(&this->avatarColorInfo,in_stack_ffffffe8);
                    /* try { // try from 0805b7fe to 0805b802 has its CatchHandler @ 0805b805 */
  CNRDItemInfoList::~CNRDItemInfoList(&this->mItemInfo,in_stack_ffffffe8);
                    /* try { // try from 0805b82a to 0805b82e has its CatchHandler @ 0805b831 */
  Search::~Search(&this->mSearch,in_stack_ffffffe8);
                    /* try { // try from 0805b852 to 0805b856 has its CatchHandler @ 0805b859 */
  AuctionDictionary::~AuctionDictionary(&this->mAuctionDic,in_stack_ffffffe8);
  nsl::UDPSocket::~UDPSocket(&this->mSocketForMonitor,in_stack_ffffffe8);
  return;
}

// Address: 0x805b8a0
// Name: Auction::~Auction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:988
// Evidence: ev_08f0489b9afe2cdfdd27a3527927150ccd8b8709f15e64cc58bb03beb0c2e33a
/* DWARF original prototype: void ~Auction(Auction * this, int __in_chrg) */

void __thiscall Auction::~Auction(Auction *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~Auction(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x805b8be
// Name: Auction::GetItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:997
// Evidence: ev_9a5d6df0a02bb02e3a00d833f6d6bf51f1af20380d87aba39a6bd198c9beb54a
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: STItemInfo * GetItemInfo(Auction * this, ulong itemId) */

STItemInfo * __thiscall Auction::GetItemInfo(Auction *this,ulong itemId)

{
  STItemInfo *pSVar1;
  
  pSVar1 = CNRDItemInfoList::GetItemInfo(&this->mItemInfo,itemId);
  return pSVar1;
}

// Address: 0x805b8de
// Name: Auction::GetAvatarColorName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1003
// Evidence: ev_574fc47e53eb65d465b4d704e26147fb8b9a70de8e119a36efd4bf12f9c144da
/* WARNING: Type propagation algorithm not settling */
/* DWARF original prototype: char * GetAvatarColorName(Auction * this, int color_key) */

char * __thiscall Auction::GetAvatarColorName(Auction *this,int color_key)

{
  bool bVar1;
  int iVar2;
  char *pcVar3;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_28;
  stAvatarExpansionInfo_t local_24;
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  local_20;
  
                    /* Unresolved local var: stAvatarExpansionInfo_t expansionInfo@[???]
                       Unresolved local var: ColorNameMap * tempMap@[???]
                       Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       itr@[???] */
  iVar2 = GetAvatarExpansionInfo(this,color_key,&local_24);
  if (iVar2 == 1) {
    pcVar3 = "";
  }
  else if ((local_24.color[0] < 0) || (0x1ff < local_24.color[0])) {
    pcVar3 = "";
  }
  else {
    local_20._M_t._M_impl._M_header._M_right =
         (_Base_ptr)&(this->avatarColorInfo).avatarColorNameMap;
    if (local_20._M_t._M_impl._M_header._M_right == (_Base_ptr)0x0) {
      pcVar3 = "";
    }
    else {
      local_20._M_t._M_impl._M_header._M_color = (_Rb_tree_color)local_24.color[0];
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::find(&local_20,(int *)local_20._M_t._M_impl._M_header._M_right);
      std::
      _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
      ::_Rb_tree_const_iterator
                (&local_28,
                 (_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_20);
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
             *)&local_20._M_t._M_impl._M_header._M_left);
      std::
      _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
      ::_Rb_tree_const_iterator
                ((_Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_20._M_t._M_impl._M_header._M_parent,
                 (_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_20._M_t._M_impl._M_header._M_left);
      bVar1 = std::
              _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
              ::operator!=(&local_28,
                           (_Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                            *)&local_20._M_t._M_impl._M_header._M_parent);
      if (bVar1) {
        std::
        _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
        ::operator->(&local_28);
        pcVar3 = (char *)std::string::c_str();
      }
      else {
        pcVar3 = "";
      }
    }
  }
  return pcVar3;
}

// Address: 0x805b9dc
// Name: Auction::IsStackableCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1033
// Evidence: ev_b1b8cc2d135df80af195b32e722c0c8bd4d6831a21ba3e2b16c516b168365697
/* DWARF original prototype: bool IsStackableCategory(Auction * this, ushort category) */

bool __thiscall Auction::IsStackableCategory(Auction *this,ushort category)

{
  bool bVar1;
  
  if (((((category < 13000) || (0x32ce < category)) && ((category < 30000 || (0x7598 < category))))
      && ((category < 31000 || (0x7a49 < category)))) && ((category < 33000 || (0x80ec < category)))
     ) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x805ba37
// Name: PrintDnfItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1048
// Evidence: ev_7d79b0b3ab973bbfc64e675d87ed98cca5b6548ecf1387310866fbbf6ec17e5b
void PrintDnfItemInfo(DnfItemInfo *item,char *pOutBuffer)

{
  sprintf(pOutBuffer,"s:%d, id:%d,up:%d,sc:%d,add:%d,en:%d,ex:%d",(uint)item->seal,item->item_id,
          (uint)((item->field_2).uniItemAttr & 0x1f),(uint)((item->field_2).uniItemAttr >> 5),
          item->add_info,(uint)item->endurance,item->extendInfo);
  return;
}

// Address: 0x805bac2
// Name: Auction::SendMessageToMonitor
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1059
// Evidence: ev_43de639aa6fd1466bc5fa6b1238de49d1d546c4162f5fdba531dfd1bdc8780d8
/* DWARF original prototype: void SendMessageToMonitor(Auction * this, uint characId, uchar
   messageId, ulong itemId, RandomOption * _roi_option) */

void __thiscall
Auction::SendMessageToMonitor
          (Auction *this,uint characId,uchar messageId,ulong itemId,RandomOption *_roi_option)

{
  TraceLog *this_00;
  PAY_TYPE PVar1;
  Script *pSVar2;
  char *szDestIp;
  int iVar3;
  Packet_Monitor_Notify_Auction_Mail local_32;
  
                    /* Unresolved local var: Packet_Monitor_Notify_Auction_Mail packet@[???] */
  this_00 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (this_00,8,"SendMessageToMonitor(), characId(%u), messageId(%hhu), itemId(%u)",characId,
             (uint)messageId,itemId);
  Packet_Monitor_Notify_Auction_Mail::Packet_Monitor_Notify_Auction_Mail(&local_32);
  local_32.m_nCharacNo = characId;
  local_32.iIdByChannel = 0;
  local_32.m_nItemId = itemId;
  local_32.m_nNotifyNo = messageId;
  PVar1 = GetPayType(this);
  local_32.m_nPayType = (uchar)PVar1;
  local_32.randomOption.option_._0_4_ = *(undefined4 *)_roi_option->option_;
  local_32.randomOption.option_._4_4_ = *(undefined4 *)&_roi_option->option_[1].first_value_;
  local_32.randomOption._8_4_ = *(undefined4 *)&_roi_option->option_[2].second_value_;
  local_32.randomOption._12_2_ = *(undefined2 *)&(_roi_option->modify_option_).second_value_;
  pSVar2 = nsl::G_Script();
  szDestIp = nsl::Script::findCharValue(pSVar2,1,1);
  pSVar2 = nsl::G_Script();
  iVar3 = nsl::Script::findIntValue(pSVar2,1,2);
  nsl::UDPSocket::send(&this->mSocketForMonitor,(char *)&local_32,0x26,(ushort)iVar3,szDestIp);
  return;
}

// Address: 0x805bbbc
// Name: Auction::SetMaxHistoryAuctionId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1092
// Evidence: ev_f175ea279585a7ec173c177c9f2656359eaf6216379dd2daef97f6bdb83cf146
/* WARNING: Removing unreachable block (ram,0x0805bbe3) */
/* DWARF original prototype: void SetMaxHistoryAuctionId(Auction * this, __int64 auctionId) */

void __thiscall Auction::SetMaxHistoryAuctionId(Auction *this,__int64 auctionId)

{
  undefined4 uVar1;
  __int64 _Var2;
  TraceLog *this_00;
  
  if (this->mMaxAuctionId < auctionId) {
    this->mMaxAuctionId = auctionId;
    _Var2 = this->mMaxAuctionId;
    uVar1 = *(undefined4 *)((int)&this->mMaxAuctionId + 4);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (this_00,0,"SetMaxHistoryAuctionId() triggered!!! au_id : %llu",(int)_Var2,uVar1);
  }
  return;
}

// Address: 0x805bc2c
// Name: Auction::TransErrToReason
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1101
// Evidence: ev_ac1bf437b42bc60aa6957d7ab58e4dab1e844eaf21023dde3ff6cd35db24d72a
/* DWARF original prototype: int TransErrToReason(Auction * this, int err_no) */

int __thiscall Auction::TransErrToReason(Auction *this,int err_no)

{
  int iVar1;
  
  switch(err_no) {
  case 0x1f:
  case 0x26:
    iVar1 = 0x98;
    break;
  default:
    iVar1 = 0x99;
    break;
  case 0x23:
    iVar1 = 0x91;
    break;
  case 0x24:
    iVar1 = 0x96;
    break;
  case 0x2b:
    iVar1 = 0x9a;
    break;
  case 0x2d:
    iVar1 = 0x9b;
    break;
  case 0x2e:
    iVar1 = 0x9c;
    break;
  case 0x2f:
    iVar1 = 0x9d;
    break;
  case 0x31:
    iVar1 = 0x9e;
    break;
  case 0x37:
    iVar1 = 0x76;
  }
  return iVar1;
}

// Address: 0x805bc8a
// Name: Auction::IsPrivateStoreOpen
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1145
// Evidence: ev_ae1ca4244080cc510995e4da1311c7ada529e608c97b9e935c154556888ae170
/* DWARF original prototype: bool IsPrivateStoreOpen(Auction * this, int cId) */

bool __thiscall Auction::IsPrivateStoreOpen(Auction *this,int cId)

{
  bool bVar1;
  _Const_Base_ptr local_20 [3];
  _Rb_tree_const_iterator<int> local_14;
  _Rb_tree_const_iterator<int> local_10 [3];
  
                    /* Unresolved local var: _Rb_tree_const_iterator<int> iter@[???] */
  std::_Rb_tree_const_iterator<int>::_Rb_tree_const_iterator(&local_14);
  std::set<int,_std::less<int>,_std::allocator<int>_>::find
            ((set<int,_std::less<int>,_std::allocator<int>_> *)local_20,(int *)&this->mCidSet);
  local_14._M_node = local_20[0];
  std::set<int,_std::less<int>,_std::allocator<int>_>::end
            ((set<int,_std::less<int>,_std::allocator<int>_> *)local_10);
  bVar1 = std::_Rb_tree_const_iterator<int>::operator==(&local_14,local_10);
  return !bVar1;
}

// Address: 0x805bd02
// Name: Auction::ClosePrivateStore
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1161
// Evidence: ev_81e699da21e2e4c8913819f2afdc5b55468cc44aceafd912820cecb2d68e0259
/* DWARF original prototype: void ClosePrivateStore(Auction * this, memberIdentificationNumber_t
   mid) */

void __thiscall Auction::ClosePrivateStore(Auction *this,memberIdentificationNumber_t mid)

{
  bool bVar1;
  char *pcVar2;
  char *pcVar3;
  TraceLog *this_00;
  pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_> *ppVar4;
  int *piVar5;
  int local_24;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
  local_20;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
  local_1c;
  _Base_ptr local_18;
  _Base_ptr local_14;
  _Base_ptr local_10;
  
                    /* Unresolved local var: MidMapIter iter@[???] */
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::find((map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
          *)&local_20,(uint *)&this->mIdMap);
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::end((map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
         *)&local_1c);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
          ::operator==(&local_20,&local_1c);
  if (bVar1) {
    pcVar2 = NumberToString(mid,0);
    pcVar3 = nsl::GetErrorStr(0x30);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"ERROR: Auction::ClosePrivateStore(), %s, mid:%s",pcVar3,pcVar2)
    ;
  }
  else {
                    /* Unresolved local var: vector<int,_std::allocator<int>_> * cIdList@[???]
                       Unresolved local var: int size@[???]
                       Unresolved local var: int cId@[???] */
    ppVar4 = std::
             _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
             ::operator->(&local_20);
    local_18 = (_Base_ptr)&ppVar4->second;
    local_14 = (_Base_ptr)
               std::vector<int,_std::allocator<int>_>::size
                         ((vector<int,_std::allocator<int>_> *)local_18);
                    /* Unresolved local var: int i@[???] */
    for (local_10 = (_Base_ptr)0x0; (int)local_10 < (int)local_14;
        local_10 = (_Base_ptr)((int)&local_10->_M_color + 1)) {
      piVar5 = std::vector<int,_std::allocator<int>_>::operator[]
                         ((vector<int,_std::allocator<int>_> *)local_18,(size_t)local_10);
      local_24 = *piVar5;
      std::set<int,_std::less<int>,_std::allocator<int>_>::erase(&this->mCidSet,&local_24);
    }
  }
  return;
}

// Address: 0x805be1a
// Name: Auction::OpenPrivateStore
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1187
// Evidence: ev_c1731e8aa8990c9b0f2b48b33bd477c45bb9882bf25461398921a36060952513
/* DWARF original prototype: void OpenPrivateStore(Auction * this, memberIdentificationNumber_t mid,
   int characterNum, int * character_ids) */

void __thiscall
Auction::OpenPrivateStore
          (Auction *this,memberIdentificationNumber_t mid,int characterNum,int *character_ids)

{
  bool bVar1;
  pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_> *ppVar2;
  int *piVar3;
  vector<int,_std::allocator<int>_> *this_00;
  vector<int,_std::allocator<int>_> *__x;
  int local_3c;
  vector<int,_std::allocator<int>_> local_38;
  undefined1 local_2c [8];
  set<int,_std::less<int>,_std::allocator<int>_> local_24;
  
                    /* Unresolved local var: MidMapIter iter@[???]
                       Unresolved local var: vector<int,_std::allocator<int>_> cIdList@[???] */
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::find((map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
          *)local_2c,(uint *)&this->mIdMap);
  std::
  map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
  ::end((map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
         *)(local_2c + 4));
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
                        *)local_2c,
                       (_Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
                        *)(local_2c + 4));
  if (bVar1) {
                    /* Unresolved local var: vector<int,_std::allocator<int>_> *
                       cIdListPrevious@[???]
                       Unresolved local var: int size@[???]
                       Unresolved local var: int cId@[???] */
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>
                           *)local_2c);
    local_24._M_t._M_impl._M_header._M_parent = (_Base_ptr)&ppVar2->second;
    local_24._M_t._M_impl._M_header._M_left =
         (_Base_ptr)
         std::vector<int,_std::allocator<int>_>::size
                   ((vector<int,_std::allocator<int>_> *)local_24._M_t._M_impl._M_header._M_parent);
                    /* Unresolved local var: int i@[???] */
    for (local_24._M_t._M_impl._M_header._M_right = (_Base_ptr)0x0;
        (int)local_24._M_t._M_impl._M_header._M_right < (int)local_24._M_t._M_impl._M_header._M_left
        ; local_24._M_t._M_impl._M_header._M_right =
               (_Base_ptr)((int)&(local_24._M_t._M_impl._M_header._M_right)->_M_color + 1)) {
      piVar3 = std::vector<int,_std::allocator<int>_>::operator[]
                         ((vector<int,_std::allocator<int>_> *)
                          local_24._M_t._M_impl._M_header._M_parent,
                          (size_t)local_24._M_t._M_impl._M_header._M_right);
      local_3c = *piVar3;
      std::set<int,_std::less<int>,_std::allocator<int>_>::erase(&this->mCidSet,&local_3c);
    }
  }
  std::vector<int,_std::allocator<int>_>::vector(&local_38);
                    /* Unresolved local var: int i@[???] */
  for (local_24._M_t._M_impl._M_node_count = 0;
      (int)local_24._M_t._M_impl._M_node_count < characterNum;
      local_24._M_t._M_impl._M_node_count = local_24._M_t._M_impl._M_node_count + 1) {
                    /* try { // try from 0805bf04 to 0805bf6a has its CatchHandler @ 0805bf6d */
    std::vector<int,_std::allocator<int>_>::push_back
              (&local_38,character_ids + local_24._M_t._M_impl._M_node_count);
    std::set<int,_std::less<int>,_std::allocator<int>_>::insert(&local_24,(int *)&this->mCidSet);
  }
  this_00 = std::
            map<unsigned_int,_std::vector<int,_std::allocator<int>_>,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_std::vector<int,_std::allocator<int>_>_>_>_>
            ::operator[](&this->mIdMap,&mid);
  __x = &local_38;
  std::vector<int,_std::allocator<int>_>::operator=(this_00,__x);
  std::vector<int,_std::allocator<int>_>::~vector(&local_38,(int)__x);
  return;
}

// Address: 0x805bf9e
// Name: Auction::CheckItemType
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1217
// Evidence: ev_ddaa589272d894450b69366fb4b9c6bcfbe2c88f96f897750544a099fb02fa7f
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: EnumAuctionItemType CheckItemType(Auction * this, ulong itemId) */

EnumAuctionItemType __thiscall Auction::CheckItemType(Auction *this,ulong itemId)

{
  bool bVar1;
  STItemInfo *pSVar2;
  uint category;
  EnumAuctionItemType EVar3;
  
  if (itemId == 0) {
    EVar3 = AUCTION_ITEM_TYPE_UNKNOWN;
  }
  else {
                    /* Unresolved local var: int category@[???] */
    pSVar2 = GetItemInfo(this,itemId);
    category = (uint)pSVar2->category_;
    bVar1 = IsAvatarCategory(this,category);
    if (bVar1) {
      EVar3 = AUCTION_ITEM_TYPE_AVATAR;
    }
    else if ((category < 0x36b1) || (0x36b4 < category)) {
      EVar3 = AUCTION_ITEM_TYPE_PLAIN;
    }
    else {
      EVar3 = AUCTION_ITEM_TYPE_CREATURE;
    }
  }
  return EVar3;
}

// Address: 0x805c00a
// Name: Auction::RegistChkMapForAvatarCreature
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1239
// Evidence: ev_83a58169ddecd133c2ff8a4cc3537376d5ee0d1395d3d21bd21d2ce91afa4a09
/* DWARF original prototype: bool RegistChkMapForAvatarCreature(Auction * this, bool isAvatar, int
   ui_id) */

bool __thiscall Auction::RegistChkMapForAvatarCreature(Auction *this,bool isAvatar,int ui_id)

{
  bool bVar1;
  char *pcVar2;
  _Base_ptr local_24;
  undefined1 local_20;
  _Rb_tree_iterator<std::pair<const_int,_char>_> local_18;
  _Rb_tree_iterator<std::pair<const_int,_char>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_char>_> local_10 [3];
  
  local_20 = isAvatar;
                    /* Unresolved local var: IntCharMapIter iter@[???] */
  std::_Rb_tree_iterator<std::pair<const_int,_char>_>::_Rb_tree_iterator(&local_18);
  if (local_20 == _S_red) {
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::find
              ((map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_> *)
               &local_24,(int *)&this->mCreatureDupChkMap);
    local_18._M_node = local_24;
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::end
              ((map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_> *)
               local_10);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_char>_>::operator==(&local_18,local_10);
    if (!bVar1) {
      return false;
    }
    pcVar2 = std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::
             operator[](&this->mCreatureDupChkMap,&ui_id);
    *pcVar2 = 'C';
  }
  else {
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::find
              ((map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_> *)
               &local_24,(int *)&this->mAvatarDupChkMap);
    local_18._M_node = local_24;
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::end
              ((map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_> *)
               &local_14);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_char>_>::operator==(&local_18,&local_14);
    if (!bVar1) {
      return false;
    }
    pcVar2 = std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::
             operator[](&this->mAvatarDupChkMap,&ui_id);
    *pcVar2 = 'A';
  }
  return true;
}

// Address: 0x805c132
// Name: Auction::UnregistChkMapForAvatarCreature
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1270
// Evidence: ev_e4975483b71b71e503dfdcbc156b922c92bc9a4bc56dc46f809796120266b7c6
/* DWARF original prototype: void UnregistChkMapForAvatarCreature(Auction * this, bool isAvatar, int
   ui_id) */

void __thiscall Auction::UnregistChkMapForAvatarCreature(Auction *this,bool isAvatar,int ui_id)

{
  if (isAvatar) {
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::erase
              (&this->mAvatarDupChkMap,&ui_id);
  }
  else {
    std::map<int,_char,_std::less<int>,_std::allocator<std::pair<const_int,_char>_>_>::erase
              (&this->mCreatureDupChkMap,&ui_id);
  }
  return;
}

// Address: 0x805c178
// Name: Auction::IsAvatarCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1283
// Evidence: ev_16e2be27e621a33a3fd06ae2c55fa2f48a0fb262b320005b28bc50591d524edb
/* DWARF original prototype: bool IsAvatarCategory(Auction * this, int category) */

bool __thiscall Auction::IsAvatarCategory(Auction *this,int category)

{
  bool bVar1;
  
  if ((((category < 15000) || (0x3dc3 < category)) && ((category < 17000 || (0x4593 < category))))
     && ((((category < 19000 || (0x4d63 < category)) && ((category < 21000 || (0x5533 < category))))
         && (((category < 23000 || (0x5d03 < category)) &&
             ((category < 25000 || (0x64d3 < category)))))))) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x805c1f6
// Name: Auction::isEmblemAvatar
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1295
// Evidence: ev_30311ba6d150da602935618ec6bf47d40eaa9876ad56ec345dcb34d0ee8ebf97
/* DWARF original prototype: bool isEmblemAvatar(Auction * this, int category) */

bool __thiscall Auction::isEmblemAvatar(Auction *this,int category)

{
  bool bVar1;
  
  if (((((category < 19000) || (0x4d63 < category)) && ((category < 21000 || (0x5533 < category))))
      && ((category < 23000 || (0x5d03 < category)))) && ((category < 25000 || (0x64d3 < category)))
     ) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x805c250
// Name: Auction::isValidEmblemAvatar
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1305
// Evidence: ev_9dfd2c6167c7c4b2f4114f20e81b1971261e21854201ab6c9ec9af00ce53d364
/* DWARF original prototype: bool isValidEmblemAvatar(Auction * this, int category,
   avatarEmblemType_t emblemSocketType_) */

bool __thiscall
Auction::isValidEmblemAvatar(Auction *this,int category,avatarEmblemType_t emblemSocketType_)

{
  if (emblemSocketType_ != 0) {
    switch(category % 10) {
    case 2:
    case 3:
      if (emblemSocketType_ != 1) {
        return false;
      }
      break;
    case 4:
    case 8:
      if (emblemSocketType_ != 2) {
        return false;
      }
      break;
    case 5:
    case 6:
      if ((emblemSocketType_ != 4) && (emblemSocketType_ != 0x10)) {
        return false;
      }
      break;
    case 7:
    case 9:
      if (emblemSocketType_ != 8) {
        return false;
      }
      break;
    default:
      return false;
    }
  }
  return true;
}

// Address: 0x805c306
// Name: Auction::BuyItemApiece
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1593
// Evidence: ev_6e0a6d7dbe48202d5c918373f3808b5762676626b40de409080eacd08bf22f68
/* DWARF original prototype: int BuyItemApiece(Auction * this, __int64 auctionId, int buyerId, int
   price, int count) */

int __thiscall
Auction::BuyItemApiece(Auction *this,__int64 auctionId,int buyerId,int price,int count)

{
  char *pcVar1;
  TraceLog *this_00;
  __int64 local_24 [2];
  int local_10;
  
                    /* Unresolved local var: int return_code@[???] */
  local_24[0] = auctionId;
  local_10 = AuctionDictionary::BuyItemApiece(&this->mAuctionDic,local_24,buyerId,price,count);
  if (local_10 != 0) {
    pcVar1 = nsl::GetErrorStr(local_10);
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,5,"Auction::BuyItemApiece(), %s",pcVar1);
  }
  return local_10;
}

// Address: 0x805c384
// Name: Auction::IsOwnerVIP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1960
// Evidence: ev_cfb3cf6ca745f0eebf769a2e1a10c7fac6f3a43e0f6a25aa80ee4cb2ea62588b
/* DWARF original prototype: bool IsOwnerVIP(Auction * this, __int64 auctionId, OwnerInfo * info) */

bool __thiscall Auction::IsOwnerVIP(Auction *this,__int64 auctionId,OwnerInfo *info)

{
  uchar uVar1;
  
  uVar1 = AuctionDictionary::GetOwnerIsVIP(&this->mAuctionDic,auctionId,info);
  return uVar1 != '\0';
}

// Address: 0x805c3c0
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1962
// Evidence: ev_dc306e9a15e477bb65bd07665c8b45634523aadfc44e0f9f537b2e0f3fa4a62b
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
  }
  return;
}

// Address: 0x805c4bf
// Name: _GLOBAL__I__ZN7Auction19msAuctionServerNameE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:1962
// Evidence: ev_55b08ba67d75ee558fc4966acda3f188a807129bac5753a030c4ba0dea3f1e0d
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN7Auction19msAuctionServerNameE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

// Address: 0x805c818
// Name: Auction::getNextAuctionId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:882
// Evidence: ev_90d06433b2c3df5e4c45bcb7f49dbd1c611940ef82890b040ca9b363e26407d5
/* DWARF original prototype: __int64 getNextAuctionId(Auction * this) */

__int64 __thiscall Auction::getNextAuctionId(Auction *this)

{
  int iVar1;
  uint uVar2;
  
  iVar1 = *(int *)((int)&this->mMaxAuctionId + 4);
  uVar2 = (uint)this->mMaxAuctionId;
  *(uint *)&this->mMaxAuctionId = uVar2 + 1;
  *(uint *)((int)&this->mMaxAuctionId + 4) = iVar1 + (uint)(0xfffffffe < uVar2);
  return this->mMaxAuctionId;
}

// Address: 0x805c83e
// Name: Auction::checkMaxAuctionId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/Auction.cpp:887
// Evidence: ev_ab5a79f100f5304e9162bb8e6110fd03a9cc10b11dbd5b7139a419a4c38a991c
/* WARNING: Removing unreachable block (ram,0x0805c863) */
/* DWARF original prototype: void checkMaxAuctionId(Auction * this, __int64 auctionId) */

void __thiscall Auction::checkMaxAuctionId(Auction *this,__int64 auctionId)

{
  if (this->mMaxAuctionId < auctionId) {
    this->mMaxAuctionId = auctionId;
  }
  return;
}

