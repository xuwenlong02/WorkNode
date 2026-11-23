/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8051064
// Name: GetRandomOptionName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:119
// Evidence: ev_f033ca0752da7c3dce388276530bcaacf9b23d35140cc332dfd98f3c0cf5d026
void GetRandomOptionName(DnfItemInfo *item,char *itemName,int itemNameLength)

{
  byte bVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  byte bVar5;
  byte bVar6;
  byte bVar7;
  byte bVar8;
  byte bVar9;
  byte bVar10;
  uint uVar11;
  
  if ((item->random_option_).modify_option_.option_index_ == '\0') {
    uVar11 = 0xffffffff;
  }
  else {
    uVar11 = (uint)((item->random_option_).modify_seed_.field_0.seed_ & 3);
  }
  bVar1 = (item->random_option_).seed_.field_0.seed_;
  bVar2 = RandomOption::get_second_value(&item->random_option_,ENUM_RANDOM_OPTION_THIRD);
  bVar3 = RandomOption::get_first_value(&item->random_option_,ENUM_RANDOM_OPTION_THIRD);
  bVar4 = RandomOption::get_option_index(&item->random_option_,ENUM_RANDOM_OPTION_THIRD);
  bVar5 = RandomOption::get_second_value(&item->random_option_,ENUM_RANDOM_OPTION_SECOND);
  bVar6 = RandomOption::get_first_value(&item->random_option_,ENUM_RANDOM_OPTION_SECOND);
  bVar7 = RandomOption::get_option_index(&item->random_option_,ENUM_RANDOM_OPTION_SECOND);
  bVar8 = RandomOption::get_second_value(&item->random_option_,ENUM_RANDOM_OPTION_FIRST);
  bVar9 = RandomOption::get_first_value(&item->random_option_,ENUM_RANDOM_OPTION_FIRST);
  bVar10 = RandomOption::get_option_index(&item->random_option_,ENUM_RANDOM_OPTION_FIRST);
  snprintf(itemName,itemNameLength,"@%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d@",item->item_id,
           (uint)bVar10,(uint)bVar9,(uint)bVar8,(uint)bVar7,(uint)bVar6,(uint)bVar5,(uint)bVar4,
           (uint)bVar3,(uint)bVar2,(uint)bVar1,uVar11);
  return;
}

// Address: 0x80511fa
// Name: AuctionDictionary::AddItemAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:153
// Evidence: ev_9f1de0add494339bd6035c9890b6b04af2c654c6b6ecb64facbcf69ddac12b9d
/* DWARF original prototype: int AddItemAveragePrice(AuctionDictionary * this, ulong itemId, uchar
   itemUpgradeValue, int price, bool * rFristAdd, int * rAveragePrice, bool isStack, ROI_AverageKey
   * _roi_average_key, uint * _real_purchase_cnt, uchar itemRefineValue) */

int __thiscall
AuctionDictionary::AddItemAveragePrice
          (AuctionDictionary *this,ulong itemId,uchar itemUpgradeValue,int price,bool *rFristAdd,
          int *rAveragePrice,bool isStack,ROI_AverageKey *_roi_average_key,uint *_real_purchase_cnt,
          uchar itemRefineValue)

{
  int iVar1;
  
                    /* Unresolved local var: int return_code@[???] */
  iVar1 = AveragePriceDictionary::AddItemAveragePrice
                    (&this->mAvrgPriceDic,itemId,itemUpgradeValue,price,rFristAdd,rAveragePrice,
                     isStack,_roi_average_key,_real_purchase_cnt,itemRefineValue);
  return iVar1;
}

// Address: 0x805127a
// Name: AuctionDictionary::GetAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:187
// Evidence: ev_4b59be4ec5b7827d6f768481f58820d382258a1889005f9cd2fe77e3e7dad252
/* DWARF original prototype: int GetAveragePrice(AuctionDictionary * this, ulong itemId, uchar
   itemUpgradeValue, ROI_AverageKey * _roi_average_key, uchar itemRefineValue, int *
   pOutAveragePrice) */

int __thiscall
AuctionDictionary::GetAveragePrice
          (AuctionDictionary *this,ulong itemId,uchar itemUpgradeValue,
          ROI_AverageKey *_roi_average_key,uchar itemRefineValue,int *pOutAveragePrice)

{
  int iVar1;
  
                    /* Unresolved local var: int return_code@[???] */
  iVar1 = AveragePriceDictionary::GetItemAveragePrice
                    (&this->mAvrgPriceDic,itemId,itemUpgradeValue,_roi_average_key,itemRefineValue,
                     pOutAveragePrice);
  return iVar1;
}

// Address: 0x80512d6
// Name: AuctionDictionary::dic_Set_ROI_Constraint
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:202
// Evidence: ev_debfb563efacc6105017d33b1d7f18a3481c65013169d3f6f68408a78748575e
/* DWARF original prototype: int dic_Set_ROI_Constraint(AuctionDictionary * this,
   ROI_Average_Constraint * _roi_average_constraint) */

int __thiscall
AuctionDictionary::dic_Set_ROI_Constraint
          (AuctionDictionary *this,ROI_Average_Constraint *_roi_average_constraint)

{
  bool bVar1;
  
                    /* Unresolved local var: int return_code@[???] */
  bVar1 = AveragePriceDictionary::aver_Set_ROI_Constraint
                    (&this->mAvrgPriceDic,_roi_average_constraint);
  return (uint)bVar1;
}

// Address: 0x8051306
// Name: AuctionDictionary::RegistItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:225
// Evidence: ev_6da2a4bed48f4e109c7e7157e610173b9ea5f4a51e4d154613b9a0cf657a059b
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int RegistItem(AuctionDictionary * this, __int64 auctionId, int
   ownerId, char * ownerName, int price, int instantPrice, uint blackPoint, int unitPrice,
   DnfItemInfo * itemInfo, long expireTime, int buyerId, char * buyerName, ROI_Category *
   _roi_category_key, char userType, char * owner_nexon_id) */

int __thiscall
AuctionDictionary::RegistItem
          (AuctionDictionary *this,__int64 auctionId,int ownerId,char *ownerName,int price,
          int instantPrice,uint blackPoint,int unitPrice,DnfItemInfo *itemInfo,long expireTime,
          int buyerId,char *buyerName,ROI_Category *_roi_category_key,char userType,
          char *owner_nexon_id)

{
  ExpireTimeDictionaryData *pEVar1;
  ushort uVar2;
  char cVar3;
  __int64 auctionId_00;
  bool bVar4;
  uchar refine;
  uchar uVar5;
  uchar upgrade;
  size_t __n;
  pair<const_int,_AuctionDictionary::CharacterNameStruct*> *ppVar6;
  ulong itemId;
  undefined3 in_stack_0000003d;
  _Base_ptr local_ac;
  undefined1 local_a8;
  __int64 local_a4;
  CharacterNameStruct *local_98;
  CharacterNameStruct *local_94;
  undefined1 local_90 [8];
  char local_88;
  AuctionDictionaryData *local_84;
  undefined1 local_80 [20];
  pair<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> local_6c;
  undefined1 local_60 [12];
  pair<const_int,_AuctionDictionary::CharacterNameStruct*> local_54;
  pair<int,_AuctionDictionary::CharacterNameStruct*> local_4c;
  undefined1 local_44 [12];
  pair<const_int,_AuctionDictionary::CharacterNameStruct*> local_38;
  pair<int,_AuctionDictionary::CharacterNameStruct*> local_30;
  DWORD local_28;
  int local_24;
  STItemInfo *local_20;
  
  local_a8 = userType;
                    /* Unresolved local var: AuctionDictionaryData * ptr_data@[???]
                       Unresolved local var: int error_code@[???]
                       Unresolved local var:
                       pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
                       in_pair@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                       char_name_iter@[???]
                       Unresolved local var: int instancePricePerUnit@[???]
                       Unresolved local var: STItemInfo * pItemInfo@[???] */
  local_28 = 0;
  local_a4 = auctionId;
  bVar4 = isInvalidPrice(this,price);
  if (!bVar4) {
    price = -1;
  }
  bVar4 = isInvalidPrice(this,instantPrice);
  if (!bVar4) {
    instantPrice = -1;
  }
  if ((instantPrice < -1) || (price < -1)) {
    local_28 = 0x26;
  }
  else if ((instantPrice == -1) && (price == -1)) {
    local_28 = 0x26;
  }
  else if ((instantPrice == -1) || (price <= instantPrice)) {
    if (local_a4 == 0) {
      local_28 = 4;
    }
    else {
      local_84 = nsl::
                 object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>
                 ::malloc(&this->mAuctionDicDataPool);
      memset(local_84,0,0x84);
      if (local_84 == (AuctionDictionaryData *)0x0) {
        local_28 = 9;
      }
      else {
        local_84->buyer_id = buyerId;
        local_84->instant_price = instantPrice;
        *(undefined4 *)&local_84->item_info = *(undefined4 *)itemInfo;
        *(undefined4 *)((int)&(local_84->item_info).item_id + 3) =
             *(undefined4 *)((int)&itemInfo->item_id + 3);
        *(undefined4 *)((int)&(local_84->item_info).add_info + 2) =
             *(undefined4 *)((int)&itemInfo->add_info + 2);
        (local_84->item_info).extendInfo = itemInfo->extendInfo;
        uVar2 = itemInfo->abilityValue_;
        cVar3 = (itemInfo->guid_).data_[0];
        (local_84->item_info).abilityType_ = itemInfo->abilityType_;
        (local_84->item_info).abilityValue_ = uVar2;
        (local_84->item_info).guid_.data_[0] = cVar3;
        *(undefined4 *)((local_84->item_info).guid_.data_ + 1) =
             *(undefined4 *)((itemInfo->guid_).data_ + 1);
        *(undefined4 *)((local_84->item_info).guid_.data_ + 5) =
             *(undefined4 *)((itemInfo->guid_).data_ + 5);
        *(undefined4 *)((local_84->item_info).guid_.data_ + 9) =
             *(undefined4 *)((itemInfo->guid_).data_ + 9);
        *(undefined4 *)((local_84->item_info).random_option_.option_ + 1) =
             *(undefined4 *)((itemInfo->random_option_).option_ + 1);
        *(undefined4 *)&(local_84->item_info).random_option_.option_[2].first_value_ =
             *(undefined4 *)&(itemInfo->random_option_).option_[2].first_value_;
        *(undefined4 *)&(local_84->item_info).random_option_.modify_option_.first_value_ =
             *(undefined4 *)&(itemInfo->random_option_).modify_option_.first_value_;
        (local_84->item_info).reserved_capacity.reserved_1[0] =
             (itemInfo->reserved_capacity).reserved_1[0];
        (local_84->item_info).reserved_capacity.reserved_1[1] =
             (itemInfo->reserved_capacity).reserved_1[1];
        (local_84->item_info).reserved_capacity.reserved_2 =
             (itemInfo->reserved_capacity).reserved_2;
        local_84->owner_id = ownerId;
        local_84->price = price;
        local_84->expire_time = expireTime;
        local_84->owner_type = local_a8;
        local_84->black_point = blackPoint;
        local_84->unit_price = unitPrice;
        *(undefined4 *)&(local_84->_reg_roi_category_key).field_0 =
             *(undefined4 *)&_roi_category_key->field_0;
        *(undefined4 *)((int)&(local_84->_reg_roi_category_key).field_0 + 4) =
             *(undefined4 *)((int)&_roi_category_key->field_0 + 4);
        (local_84->_reg_roi_category_key).field_1 = _roi_category_key->field_1;
        __n = strlen(owner_nexon_id);
        strncpy(local_84->owner_nexon_id,owner_nexon_id,__n);
        std::
        pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
        ::pair((pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
                *)(local_90 + 4));
        std::make_pair<const___int64&,_AuctionDictionary::AuctionDictionaryData*&>
                  (&local_6c,&local_a4,&local_84);
        std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>::
        pair<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>
                  ((pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *)
                   (local_80 + 8),&local_6c);
        std::
        map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
        ::insert((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                  *)local_80,
                 (pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *)
                 &this->mAuctionDicTable);
        std::
        pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
        ::operator=((pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
                     *)(local_90 + 4),
                    (pair<std::_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>,_bool>
                     *)local_80);
        if (local_88 == '\x01') {
          if (ownerId == -1) {
            local_28 = ExpireTimeDictionary::PushRegistedItem
                                 (&this->mExprTimeDicForSystemAuction,local_84->expire_time,local_a4
                                  ,&local_84->expire_table_ptr);
          }
          else {
            local_28 = ExpireTimeDictionary::PushRegistedItem
                                 (&this->mExprTimeDic,local_84->expire_time,local_a4,
                                  &local_84->expire_table_ptr);
          }
          if (local_28 == 0) {
            local_28 = CharacterDictionary::AddAuctionId(&this->mRegisterDic,ownerId,local_a4);
            if (local_28 == 0) {
              std::
              map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
              ::find((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                      *)local_90,(int *)&this->mCharacterNameTable);
              std::
              map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
              ::end((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                     *)local_60);
              bVar4 = std::
                      _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                      ::operator==((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                    *)local_90,
                                   (_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                    *)local_60);
              if (bVar4) {
                    /* Unresolved local var: CharacterNameStruct * new_character_name@[???] */
                local_94 = nsl::
                           object_pool_by_boost_pool<AuctionDictionary::CharacterNameStruct,_int,_int,_int>
                           ::malloc(&this->mCharacterNamePool);
                if (ownerId == -1) {
                  strncpy(local_94->char_name,SENDER_NPC_NAME,0xd);
                }
                else {
                  strncpy(local_94->char_name,ownerName,0xc);
                  local_94[1].char_name[0] = '\0';
                }
                std::make_pair<const_int&,_AuctionDictionary::CharacterNameStruct*&>
                          (&local_4c,&ownerId,&local_94);
                std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>::
                pair<int,_AuctionDictionary::CharacterNameStruct*>(&local_54,&local_4c);
                std::
                map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                ::insert((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                          *)(local_60 + 4),
                         (pair<const_int,_AuctionDictionary::CharacterNameStruct*> *)
                         &this->mCharacterNameTable);
              }
              else if (ownerId == -1) {
                ppVar6 = std::
                         _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                         ::operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                       *)local_90);
                strncpy(ppVar6->second->char_name,SENDER_NPC_NAME,0xd);
              }
              else {
                ppVar6 = std::
                         _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                         ::operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                       *)local_90);
                strncpy(ppVar6->second->char_name,ownerName,0xc);
                ppVar6 = std::
                         _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                         ::operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                       *)local_90);
                ppVar6->second[1].char_name[0] = '\0';
              }
              if ((buyerId != -1) && (buyerName != (char *)0x0)) {
                std::
                map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                ::find((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                        *)&local_ac,(int *)&this->mCharacterNameTable);
                local_90._0_4_ = local_ac;
                std::
                map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                ::end((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                       *)local_44);
                bVar4 = std::
                        _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                        ::operator==((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                      *)local_90,
                                     (_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                      *)local_44);
                if (bVar4) {
                    /* Unresolved local var: CharacterNameStruct * new_character_name@[???] */
                  local_98 = nsl::
                             object_pool_by_boost_pool<AuctionDictionary::CharacterNameStruct,_int,_int,_int>
                             ::malloc(&this->mCharacterNamePool);
                  strncpy(local_98->char_name,buyerName,0xc);
                  local_98[1].char_name[0] = '\0';
                  std::make_pair<const_int&,_AuctionDictionary::CharacterNameStruct*&>
                            (&local_30,&buyerId,&local_98);
                  std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>::
                  pair<int,_AuctionDictionary::CharacterNameStruct*>(&local_38,&local_30);
                  std::
                  map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                  ::insert((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                            *)(local_44 + 4),
                           (pair<const_int,_AuctionDictionary::CharacterNameStruct*> *)
                           &this->mCharacterNameTable);
                }
                else {
                  ppVar6 = std::
                           _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                           ::operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                         *)local_90);
                  strncpy(ppVar6->second->char_name,buyerName,0xc);
                  ppVar6 = std::
                           _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                           ::operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                                         *)local_90);
                  ppVar6->second[1].char_name[0] = '\0';
                }
                local_28 = CharacterDictionary::AddAuctionId(&this->mBidderDic,buyerId,local_a4);
                if (local_28 != 0) {
                  pEVar1 = local_84->expire_table_ptr;
                  *(undefined4 *)&pEVar1->auction_id = 0;
                  *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
                  CharacterDictionary::SubAuctionId(&this->mRegisterDic,ownerId,local_a4);
                  std::
                  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                  ::erase(&this->mAuctionDicTable,&local_a4);
                  return local_28;
                }
              }
              local_24 = 0;
              if (instantPrice != -1) {
                local_24 = instantPrice;
              }
              local_20 = Auction::GetItemInfo(this->mpAuction,itemInfo->item_id);
              if (local_20 != (STItemInfo *)0x0) {
                bVar4 = Auction::IsStackableCategory(this->mpAuction,local_20->category_);
                if ((bVar4) && (1 < itemInfo->add_info)) {
                  local_24 = local_24 / itemInfo->add_info;
                }
              }
              if (instantPrice == -1) {
                local_24 = 0x7fffffff;
              }
              refine = UpgradeSeparateInfo::GetUpgradeSeparate(&itemInfo->separate_info);
              uVar5 = DnfItemInfo::GetUpgradeValue(itemInfo);
              auctionId_00 = local_a4;
              upgrade = DnfItemInfo::GetUpgradeValue(itemInfo);
              itemId = DnfItemInfo::GetItemId(itemInfo);
              local_28 = Search::Insert(&this->mpAuction->mSearch,itemId,upgrade,auctionId_00,
                                        uVar5 != '\0',local_24,refine);
              if (local_28 == 0) {
                local_28 = 0;
              }
              else {
                CharacterDictionary::SubAuctionId(&this->mRegisterDic,ownerId,local_a4);
                pEVar1 = local_84->expire_table_ptr;
                *(undefined4 *)&pEVar1->auction_id = 0;
                *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
                std::
                map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                ::erase(&this->mAuctionDicTable,&local_a4);
              }
            }
            else {
              pEVar1 = local_84->expire_table_ptr;
              *(undefined4 *)&pEVar1->auction_id = 0;
              *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
              std::
              map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
              ::erase(&this->mAuctionDicTable,&local_a4);
            }
          }
          else {
            std::
            map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
            ::erase(&this->mAuctionDicTable,&local_a4);
          }
        }
        else {
          local_28 = 10;
        }
      }
    }
  }
  else {
    local_28 = 0x1f;
  }
  return local_28;
}

// Address: 0x8051b9e
// Name: AuctionDictionary::GetNowRegistedItemNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:443
// Evidence: ev_e56e84c337f36e1ffdd3aefffa91466e87c29988bea5cf23124c1be5fb3b4c3a
/* DWARF original prototype: int GetNowRegistedItemNum(AuctionDictionary * this, int ownerId) */

int __thiscall AuctionDictionary::GetNowRegistedItemNum(AuctionDictionary *this,int ownerId)

{
  int iVar1;
  
  if (ownerId == -1) {
    iVar1 = 0;
  }
  else {
    iVar1 = CharacterDictionary::NowItemNum(&this->mRegisterDic,ownerId);
  }
  return iVar1;
}

// Address: 0x8051bcc
// Name: AuctionDictionary::RegistCancel
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:461
// Evidence: ev_1c9a8da9a3487edd2325ebc337ed9e7b5246246d3e9a48ca48efe3b7a4db82ed
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int RegistCancel(AuctionDictionary * this, int ownerId, __int64
   auctionId) */

int __thiscall
AuctionDictionary::RegistCancel(AuctionDictionary *this,int ownerId,__int64 auctionId)

{
  ExpireTimeDictionaryData *pEVar1;
  bool bVar2;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar3;
  size_t sVar4;
  Auction *pAVar5;
  PAY_TYPE PVar6;
  CommonDataPool *pCVar7;
  NSLDBThread *pNVar8;
  STItemInfo *pSVar9;
  char (*pacVar10) [255];
  undefined4 uVar11;
  size_t sVar12;
  tagAUCTION_DB_EXPIRE_HISTORY *ptVar13;
  int in_GS_OFFSET;
  __int64 local_3d4 [2];
  tagGAME_DB_SEND_PACKAGE_BY_EXPIRE local_3c4;
  tagAUCTION_DB_EXPIRE_HISTORY local_e5;
  tagAUCTION_DB_DELETE_ITEM local_65;
  undefined1 local_48 [8];
  AuctionDictionaryData *local_40;
  _Base_ptr local_3c;
  _Base_ptr local_38;
  uint local_34;
  Message *local_30;
  CMsgCell *local_2c;
  Message *local_28;
  CMsgCell *local_24;
  Message *local_20;
  CMsgCell *local_1c;
  uint local_18;
  uint local_14;
  uint local_10;
  
                    /* Unresolved local var: AuctionDictionaryData * ptr_data@[???]
                       Unresolved local var: int error_code@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???]
                       Unresolved local var: EnumAuctionItemType item_type@[???]
                       Unresolved local var: int item_category@[???] */
  local_40 = (AuctionDictionaryData *)0x0;
  local_3c = (_Base_ptr)0x0;
  local_3d4[0] = auctionId;
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)local_48,(ulonglong *)&this->mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)(local_48 + 4));
  bVar2 = std::
          _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)local_48,
                       (_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)(local_48 + 4));
  if (bVar2) {
    ppVar3 = std::
             _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)local_48);
    local_40 = ppVar3->second;
  }
  if (local_40 == (AuctionDictionaryData *)0x0) {
    local_3c = (_Base_ptr)0x24;
  }
  else if (local_40->owner_id == ownerId) {
    local_3c = (_Base_ptr)Search::Delete(&this->mpAuction->mSearch,local_3d4[0]);
    if (local_3c == (_Base_ptr)0x0) {
      local_3c = (_Base_ptr)
                 CharacterDictionary::SubAuctionId
                           (&this->mRegisterDic,local_40->owner_id,local_3d4[0]);
      if (local_3c == (_Base_ptr)0x0) {
        sVar4 = std::
                map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                ::erase(&this->mAuctionDicTable,local_3d4);
        if (sVar4 == 0) {
          local_3c = (_Base_ptr)0xb;
        }
        else {
                    /* Unresolved local var: DBTR_AUCTION_DB_EXPIRE_HISTORY dbtr_history@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          tagAUCTION_DB_EXPIRE_HISTORY::tagAUCTION_DB_EXPIRE_HISTORY(&local_e5);
          local_e5.expire_time = local_40->expire_time;
          local_e5.event_type = '\x02';
          local_e5.owner_id = local_40->owner_id;
          local_e5.buyer_id = local_40->buyer_id;
          local_e5.price = local_40->price;
          local_e5.item_info._0_4_ = *(undefined4 *)&local_40->item_info;
          local_e5.item_info._4_4_ = *(undefined4 *)((int)&(local_40->item_info).item_id + 3);
          local_e5.item_info._8_4_ = *(undefined4 *)((int)&(local_40->item_info).add_info + 2);
          local_e5.item_info.extendInfo = (local_40->item_info).extendInfo;
          local_e5.item_info.abilityType_ = (local_40->item_info).abilityType_;
          local_e5.item_info.abilityValue_ = (local_40->item_info).abilityValue_;
          local_e5.item_info.guid_.data_[0] = (local_40->item_info).guid_.data_[0];
          local_e5.item_info.guid_.data_._1_4_ =
               *(undefined4 *)((local_40->item_info).guid_.data_ + 1);
          local_e5.item_info.guid_.data_._5_4_ =
               *(undefined4 *)((local_40->item_info).guid_.data_ + 5);
          local_e5.item_info._28_4_ = *(undefined4 *)((local_40->item_info).guid_.data_ + 9);
          local_e5.item_info.random_option_.option_._3_4_ =
               *(undefined4 *)((local_40->item_info).random_option_.option_ + 1);
          local_e5.item_info.random_option_._7_4_ =
               *(undefined4 *)&(local_40->item_info).random_option_.option_[2].first_value_;
          local_e5.item_info._40_4_ =
               *(undefined4 *)&(local_40->item_info).random_option_.modify_option_.first_value_;
          local_e5.item_info.reserved_capacity.reserved_1[0] =
               (local_40->item_info).reserved_capacity.reserved_1[0];
          local_e5.item_info.reserved_capacity.reserved_1[1] =
               (local_40->item_info).reserved_capacity.reserved_1[1];
          local_e5.item_info.reserved_capacity.reserved_2 =
               (local_40->item_info).reserved_capacity.reserved_2;
          local_e5.unit_price = local_40->unit_price;
          local_e5._reg_roi_category_key.field_0._high_category_key._0_4_ =
               *(undefined4 *)&(local_40->_reg_roi_category_key).field_0;
          local_e5._reg_roi_category_key.field_0._high_category_key._4_4_ =
               *(undefined4 *)((int)&(local_40->_reg_roi_category_key).field_0 + 4);
          local_e5._reg_roi_category_key.field_1 = (local_40->_reg_roi_category_key).field_1;
          local_e5.auction_id = local_3d4[0];
          pAVar5 = G_Auction();
          PVar6 = Auction::GetPayType(pAVar5);
          if (PVar6 == PAY_TYPE_POINT) {
            local_e5.commission = 0;
            local_e5.owner_type = local_40->owner_type;
          }
          local_e5.owner_postal_id = 0;
          local_e5.buyer_postal_id = 0;
          pCVar7 = nsl::DataPools::getCommonDataPool
                             (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_30 = nsl::CommonDataPool::createMessage(pCVar7,3);
          local_2c = nsl::Message::getCellFromMessage(local_30);
          nsl::CMsgCell::operator<<(local_2c,&local_e5.super_DBTR_HEADER);
          pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(pNVar8,local_30);
                    /* Unresolved local var: DBTR_AUCTION_DB_DELETE_ITEM dbtr_delete_item@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          tagAUCTION_DB_DELETE_ITEM::tagAUCTION_DB_DELETE_ITEM(&local_65);
          local_65.auction_id = local_3d4[0];
          pCVar7 = nsl::DataPools::getCommonDataPool
                             (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_28 = nsl::CommonDataPool::createMessage(pCVar7,3);
          local_24 = nsl::Message::getCellFromMessage(local_28);
          nsl::CMsgCell::operator<<(local_24,&local_65.super_DBTR_HEADER);
          pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(pNVar8,local_28);
                    /* Unresolved local var: DBTR_GAME_DB_SEND_PACKAGE_BY_EXPIRE
                       dbtr_expire_package@[???]
                       Unresolved local var: char[128] _itemName@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          tagGAME_DB_SEND_PACKAGE_BY_EXPIRE::tagGAME_DB_SEND_PACKAGE_BY_EXPIRE(&local_3c4);
          local_3c4.package_type = '\x02';
          local_3c4.send_to_owner.auction_id = local_3d4[0];
          if (*(int *)&(local_40->_reg_roi_category_key).field_0 != 0 ||
              *(int *)((int)&(local_40->_reg_roi_category_key).field_0 + 4) != 0) {
            GetRandomOptionName(&local_40->item_info,(char *)&local_e5,0x7f);
          }
          if (local_40->buyer_id == -1) {
            local_3c4.b_exist_buyer = false;
          }
          else {
                    /* Unresolved local var: int category@[???] */
            local_3c4.b_exist_buyer = true;
            local_3c = (_Base_ptr)
                       CharacterDictionary::SubAuctionId
                                 (&this->mBidderDic,local_40->buyer_id,local_3d4[0]);
            if (local_3c != (_Base_ptr)0x0) {
              return (int)local_3c;
            }
            local_3c4.send_to_buyer.owner_id = local_40->owner_id;
            local_3c4.send_to_buyer.receiver = local_40->buyer_id;
            local_3c4.send_to_buyer.money = local_40->price;
            local_3c4.send_to_buyer.item_info.seal = false;
            local_3c4.send_to_buyer.item_info.item_id = 0;
            local_3c4.send_to_buyer.item_info.field_2.uniItemAttr = '\0';
            local_3c4.send_to_buyer.item_info.add_info = 0;
            local_3c4.send_to_buyer.item_info.endurance = 0;
            local_3c4.send_to_buyer.item_info.extendInfo = 0;
            local_3c4.send_to_buyer.item_info.abilityType_ = '\0';
            local_3c4.send_to_buyer.item_info.abilityValue_ = 0;
            pSVar9 = Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
            local_18 = (uint)pSVar9->category_;
            pAVar5 = G_Auction();
            PVar6 = Auction::GetPayType(pAVar5);
            if (PVar6 == PAY_TYPE_POINT) {
              bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_18);
              if (bVar2) {
                pacVar10 = (char (*) [255])
                           Auction::GetAvatarColorName
                                     (this->mpAuction,(local_40->item_info).add_info);
              }
              else {
                pacVar10 = LETTER_TEXT + 7;
              }
              Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
              uVar11 = std::string::c_str();
              snprintf(local_3c4.send_to_buyer.letter_text,0xff,LETTER_TEXT[4],uVar11,pacVar10);
            }
            else {
              bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_18);
              if (bVar2) {
                pacVar10 = (char (*) [255])
                           Auction::GetAvatarColorName
                                     (this->mpAuction,(local_40->item_info).add_info);
              }
              else {
                pacVar10 = LETTER_TEXT + 7;
              }
              if (*(int *)&(local_40->_reg_roi_category_key).field_0 == 0 &&
                  *(int *)((int)&(local_40->_reg_roi_category_key).field_0 + 4) == 0) {
                Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
                ptVar13 = (tagAUCTION_DB_EXPIRE_HISTORY *)std::string::c_str();
              }
              else {
                ptVar13 = &local_e5;
              }
              snprintf(local_3c4.send_to_buyer.letter_text,0xff,LETTER_TEXT[4],ptVar13,pacVar10);
            }
            sVar12 = strlen(local_3c4.send_to_buyer.letter_text);
            local_3c4.send_to_buyer.letter_text_length = (ushort)sVar12;
            local_3c4.send_to_buyer.temp_item_id = (local_40->item_info).item_id;
          }
          local_3c4.send_to_owner.owner_id = local_40->owner_id;
          local_3c4.send_to_owner.receiver = local_40->owner_id;
          local_3c4.send_to_owner.money = 0;
          local_3c4.send_to_owner.item_info._0_4_ = *(undefined4 *)&local_40->item_info;
          uVar11 = *(undefined4 *)((int)&(local_40->item_info).item_id + 3);
          local_3c4.send_to_owner.item_info.item_id._3_1_ = (undefined1)uVar11;
          local_3c4.send_to_owner.item_info.field_2.uniItemAttr = (uchar)((uint)uVar11 >> 8);
          local_3c4.send_to_owner.item_info.add_info._0_2_ = (undefined2)((uint)uVar11 >> 0x10);
          uVar11 = *(undefined4 *)((int)&(local_40->item_info).add_info + 2);
          local_3c4.send_to_owner.item_info.add_info._2_2_ = (undefined2)uVar11;
          local_3c4.send_to_owner.item_info.endurance = (ushort)((uint)uVar11 >> 0x10);
          local_3c4.send_to_owner.item_info.extendInfo = (local_40->item_info).extendInfo;
          local_3c4.send_to_owner.item_info.abilityType_ = (local_40->item_info).abilityType_;
          local_3c4.send_to_owner.item_info.abilityValue_ = (local_40->item_info).abilityValue_;
          local_3c4.send_to_owner.item_info.guid_.data_[0] = (local_40->item_info).guid_.data_[0];
          local_3c4.send_to_owner.item_info.guid_.data_._1_4_ =
               *(undefined4 *)((local_40->item_info).guid_.data_ + 1);
          local_3c4.send_to_owner.item_info.guid_.data_._5_4_ =
               *(undefined4 *)((local_40->item_info).guid_.data_ + 5);
          local_3c4.send_to_owner.item_info._28_4_ =
               *(undefined4 *)((local_40->item_info).guid_.data_ + 9);
          local_3c4.send_to_owner.item_info.random_option_.option_._3_4_ =
               *(undefined4 *)((local_40->item_info).random_option_.option_ + 1);
          local_3c4.send_to_owner.item_info.random_option_._7_4_ =
               *(undefined4 *)&(local_40->item_info).random_option_.option_[2].first_value_;
          local_3c4.send_to_owner.item_info._40_4_ =
               *(undefined4 *)&(local_40->item_info).random_option_.modify_option_.first_value_;
          local_3c4.send_to_owner.item_info.reserved_capacity.reserved_1[0] =
               (local_40->item_info).reserved_capacity.reserved_1[0];
          local_3c4.send_to_owner.item_info.reserved_capacity.reserved_1[1] =
               (local_40->item_info).reserved_capacity.reserved_1[1];
          local_3c4.send_to_owner.item_info.reserved_capacity.reserved_2 =
               (local_40->item_info).reserved_capacity.reserved_2;
          pAVar5 = G_Auction();
          PVar6 = Auction::GetPayType(pAVar5);
          if (PVar6 == PAY_TYPE_POINT) {
                    /* Unresolved local var: int category@[???] */
            pSVar9 = Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
            local_14 = (uint)pSVar9->category_;
            bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_14);
            if (bVar2) {
              pacVar10 = (char (*) [255])
                         Auction::GetAvatarColorName
                                   (this->mpAuction,
                                    CONCAT22(local_3c4.send_to_owner.item_info.add_info._2_2_,
                                             (undefined2)local_3c4.send_to_owner.item_info.add_info)
                                   );
            }
            else {
              pacVar10 = LETTER_TEXT + 7;
            }
            Auction::GetItemInfo
                      (this->mpAuction,
                       CONCAT13(local_3c4.send_to_owner.item_info.item_id._3_1_,
                                (undefined3)local_3c4.send_to_owner.item_info.item_id));
            uVar11 = std::string::c_str();
            snprintf(local_3c4.send_to_owner.letter_text,0xff,LETTER_TEXT[5],uVar11,pacVar10);
          }
          else {
                    /* Unresolved local var: int category@[???] */
            pSVar9 = Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
            local_10 = (uint)pSVar9->category_;
            bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_10);
            if (bVar2) {
              pacVar10 = (char (*) [255])
                         Auction::GetAvatarColorName
                                   (this->mpAuction,
                                    CONCAT22(local_3c4.send_to_owner.item_info.add_info._2_2_,
                                             (undefined2)local_3c4.send_to_owner.item_info.add_info)
                                   );
            }
            else {
              pacVar10 = LETTER_TEXT + 7;
            }
            if (*(int *)&(local_40->_reg_roi_category_key).field_0 == 0 &&
                *(int *)((int)&(local_40->_reg_roi_category_key).field_0 + 4) == 0) {
              Auction::GetItemInfo
                        (this->mpAuction,
                         CONCAT13(local_3c4.send_to_owner.item_info.item_id._3_1_,
                                  (undefined3)local_3c4.send_to_owner.item_info.item_id));
              ptVar13 = (tagAUCTION_DB_EXPIRE_HISTORY *)std::string::c_str();
            }
            else {
              ptVar13 = &local_e5;
            }
            snprintf(local_3c4.send_to_owner.letter_text,0xff,LETTER_TEXT[5],ptVar13,pacVar10);
          }
          local_3c4.send_to_owner.temp_item_id =
               CONCAT13(local_3c4.send_to_owner.item_info.item_id._3_1_,
                        (undefined3)local_3c4.send_to_owner.item_info.item_id);
          sVar12 = strlen(local_3c4.send_to_owner.letter_text);
          local_3c4.send_to_owner.letter_text_length = (ushort)sVar12;
          pCVar7 = nsl::DataPools::getCommonDataPool
                             (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_20 = nsl::CommonDataPool::createMessage(pCVar7,3);
          local_1c = nsl::Message::getCellFromMessage(local_20);
          nsl::CMsgCell::operator<<(local_1c,&local_3c4.super_DBTR_HEADER);
          pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(pNVar8,local_20);
          local_38 = (_Base_ptr)
                     Auction::CheckItemType(this->mpAuction,(local_40->item_info).item_id);
          if (local_38 == (_Base_ptr)0x2) {
            Auction::UnregistChkMapForAvatarCreature
                      (this->mpAuction,false,(local_40->item_info).add_info);
          }
          else if (local_38 == (_Base_ptr)0x3) {
            Auction::UnregistChkMapForAvatarCreature
                      (this->mpAuction,true,(local_40->item_info).add_info);
          }
          pSVar9 = Auction::GetItemInfo(this->mpAuction,(local_40->item_info).item_id);
          local_34 = (uint)pSVar9->category_;
          bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_34);
          if (bVar2) {
            Auction::SubAvatarEmblemInfo(this->mpAuction,(local_40->item_info).add_info);
            Auction::SubAvatarExpansionInfo(this->mpAuction,(local_40->item_info).add_info);
          }
          pEVar1 = local_40->expire_table_ptr;
          *(undefined4 *)&pEVar1->auction_id = 0;
          *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
          nsl::object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>::
          free(&this->mAuctionDicDataPool,local_40);
          local_3c = (_Base_ptr)0x0;
        }
      }
    }
  }
  else {
    local_3c = (_Base_ptr)0x2b;
  }
  return (int)local_3c;
}

// Address: 0x80525ec
// Name: AuctionDictionary::Bidding
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:982
// Evidence: ev_e37e3f3a90c29e861812c8fca11a3f53707f40628928ad7cc2ba5f1260a2f16c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int Bidding(AuctionDictionary * this, __int64 * auctionId, int buyerId,
   char * buyerName, int price, char * owner_id, int * charge_point) */

int __thiscall
AuctionDictionary::Bidding
          (AuctionDictionary *this,__int64 *auctionId,int buyerId,char *buyerName,int price,
          char *owner_id,int *charge_point)

{
  ExpireTimeDictionaryData *pEVar1;
  bool bVar2;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar3;
  PAY_TYPE PVar4;
  pair<const_int,_AuctionDictionary::CharacterNameStruct*> *ppVar5;
  size_t sVar6;
  CommonDataPool *pCVar7;
  NSLDBThread *pNVar8;
  STItemInfo *pSVar9;
  char (*pacVar10) [255];
  tagAUCTION_DB_UPPER_BIDDING *ptVar11;
  int in_GS_OFFSET;
  tagGAME_DB_SEND_PACKAGE local_24c;
  tagAUCTION_DB_UPPER_BIDDING local_e8 [2];
  CharacterNameStruct *local_68;
  undefined1 local_64 [8];
  undefined1 local_5c [8];
  undefined1 local_54 [16];
  pair<int,_AuctionDictionary::CharacterNameStruct*> local_44;
  int local_3c;
  AuctionDictionaryData *local_38;
  uint local_34;
  uint local_30;
  int local_2c;
  Message *local_28;
  CMsgCell *local_24;
  Message *local_20;
  CMsgCell *local_1c;
  uint local_18;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_data@[???]
                       Unresolved local var: int prev_buyer_id@[???]
                       Unresolved local var: int prev_bidding_price@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                       char_name_iter@[???] */
  local_3c = 0;
  local_34 = 0xffffffff;
  local_30 = 0;
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)(local_64 + 4),(ulonglong *)&this->mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)local_5c);
  bVar2 = std::
          _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)(local_64 + 4),
                       (_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)local_5c);
  if (bVar2) {
    ppVar3 = std::
             _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)(local_64 + 4));
    local_38 = ppVar3->second;
    if (local_38->owner_id == buyerId) {
      local_3c = 0x2d;
    }
    else {
      if (local_38->buyer_id == buyerId) {
        if (local_38->instant_price == -1) {
          return 0x2e;
        }
        if (local_38->instant_price != price) {
          return 0x2e;
        }
      }
      if (local_38->price == -1) {
        if (local_38->instant_price != price) {
          return 0x2f;
        }
      }
      else {
                    /* Unresolved local var: int minimum_bidding_price@[???] */
        local_2c = (int)ROUND((double)local_38->price * 1.05);
        if (local_38->price == local_2c) {
          local_2c = local_2c + 1;
        }
        if (local_38->instant_price == -1) {
          if (price < local_2c) {
            return 0x2f;
          }
        }
        else {
          PVar4 = Auction::GetPayType(this->mpAuction);
          if (PVar4 == PAY_TYPE_POINT) {
            return 0x25;
          }
          if (local_38->instant_price < local_2c) {
            local_2c = local_38->instant_price;
          }
          if (local_38->instant_price < price) {
            return 0x25;
          }
          if (price < local_2c) {
            return 0x2f;
          }
        }
      }
      std::
      map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
      ::find((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
              *)local_64,(int *)&this->mCharacterNameTable);
      std::
      map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
      ::end((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
             *)(local_5c + 4));
      bVar2 = std::_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
              ::operator==((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                            *)local_64,
                           (_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                            *)(local_5c + 4));
      if (bVar2) {
                    /* Unresolved local var: CharacterNameStruct * new_character_name@[???] */
        local_68 = nsl::
                   object_pool_by_boost_pool<AuctionDictionary::CharacterNameStruct,_int,_int,_int>
                   ::malloc(&this->mCharacterNamePool);
        strncpy(local_68->char_name,buyerName,0xc);
        std::make_pair<const_int&,_AuctionDictionary::CharacterNameStruct*&>
                  (&local_44,&buyerId,&local_68);
        std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>::
        pair<int,_AuctionDictionary::CharacterNameStruct*>
                  ((pair<const_int,_AuctionDictionary::CharacterNameStruct*> *)(local_54 + 8),
                   &local_44);
        std::
        map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
        ::insert((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
                  *)local_54,
                 (pair<const_int,_AuctionDictionary::CharacterNameStruct*> *)
                 &this->mCharacterNameTable);
      }
      else {
        ppVar5 = std::
                 _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>::
                 operator->((_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                             *)local_64);
        strncpy(ppVar5->second->char_name,buyerName,0xc);
      }
      local_30 = local_38->price;
      local_34 = local_38->buyer_id;
      if ((local_34 == 0xffffffff) ||
         (local_3c = CharacterDictionary::SubAuctionId
                               (&this->mBidderDic,local_38->buyer_id,*auctionId), local_3c == 0)) {
        if ((local_38->instant_price == -1) || (local_38->instant_price != price)) {
          local_38->buyer_id = buyerId;
          local_38->price = price;
          local_3c = CharacterDictionary::AddAuctionId(&this->mBidderDic,buyerId,*auctionId);
          if (local_3c != 0) {
            if (local_34 == 0xffffffff) {
              return local_3c;
            }
            CharacterDictionary::AddAuctionId(&this->mBidderDic,local_38->buyer_id,*auctionId);
            return local_3c;
          }
                    /* Unresolved local var: DBTR_AUCTION_DB_UPPER_BIDDING dbtr_upper_bidding@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          tagAUCTION_DB_UPPER_BIDDING::tagAUCTION_DB_UPPER_BIDDING(local_e8);
          local_e8[0].auction_id._4_4_ = *(undefined4 *)((int)auctionId + 4);
          local_e8[0].auction_id._0_4_ = (undefined4)*auctionId;
          local_e8[0].buyer_id = buyerId;
          strncpy(local_e8[0].buyer_name,buyerName,0xd);
          local_e8[0].price._0_3_ = (undefined3)price;
          local_e8[0].price._3_1_ = (undefined1)((uint)price >> 0x18);
          pCVar7 = nsl::DataPools::getCommonDataPool
                             (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_28 = nsl::CommonDataPool::createMessage(pCVar7,3);
          local_24 = nsl::Message::getCellFromMessage(local_28);
          nsl::CMsgCell::operator<<(local_24,&local_e8[0].super_DBTR_HEADER);
          pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(pNVar8,local_28);
        }
        else {
          pEVar1 = local_38->expire_table_ptr;
          *(undefined4 *)&pEVar1->auction_id = 0;
          *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
          local_38->buyer_id = buyerId;
          local_3c = makeSuccessfulBid(this,*auctionId,local_38,true,charge_point);
          if (local_3c != 0) {
            if (local_34 == 0xffffffff) {
              return local_3c;
            }
            CharacterDictionary::AddAuctionId(&this->mBidderDic,local_38->buyer_id,*auctionId);
            return local_3c;
          }
          sVar6 = strlen(local_38->owner_nexon_id);
          strncpy(owner_id,local_38->owner_nexon_id,sVar6);
        }
                    /* Unresolved local var: DBTR_AUCTION_DB_BUYER_HISTORY dbtr_buyer@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
        tagAUCTION_DB_BUYER_HISTORY::tagAUCTION_DB_BUYER_HISTORY
                  ((tagAUCTION_DB_BUYER_HISTORY *)local_e8);
        local_e8[0].auction_id._4_4_ = *(undefined4 *)((int)auctionId + 4);
        local_e8[0].auction_id._0_4_ = (undefined4)*auctionId;
        local_e8[0].buyer_id = local_34;
        local_e8[0].buyer_name[0] = (undefined1)buyerId;
        local_e8[0].buyer_name[1] = buyerId._1_1_;
        local_e8[0].buyer_name[2] = buyerId._2_1_;
        local_e8[0].buyer_name[3] = buyerId._3_1_;
        local_e8[0].buyer_name[4] = (undefined1)local_30;
        local_e8[0].buyer_name[5] = local_30._1_1_;
        local_e8[0].buyer_name[6] = local_30._2_1_;
        local_e8[0].buyer_name[7] = local_30._3_1_;
        local_e8[0].buyer_name[8] = (undefined1)price;
        local_e8[0].buyer_name[9] = price._1_1_;
        local_e8[0].buyer_name[10] = price._2_1_;
        local_e8[0].buyer_name[0xb] = price._3_1_;
        local_e8[0]._45_4_ = 0;
        pCVar7 = nsl::DataPools::getCommonDataPool
                           (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
        local_20 = nsl::CommonDataPool::createMessage(pCVar7,3);
        local_1c = nsl::Message::getCellFromMessage(local_20);
        nsl::CMsgCell::operator<<(local_1c,&local_e8[0].super_DBTR_HEADER);
        pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
        nsl::NSLDBThread::PushTransaction(pNVar8,local_20);
        if (local_34 != 0xffffffff) {
                    /* Unresolved local var: char[128] _itemName@[???]
                       Unresolved local var: DBTR_GAME_DB_SEND_PACKAGE dbtrSendPackage@[???]
                       Unresolved local var: int category@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          if (*(int *)&(local_38->_reg_roi_category_key).field_0 != 0 ||
              *(int *)((int)&(local_38->_reg_roi_category_key).field_0 + 4) != 0) {
            GetRandomOptionName(&local_38->item_info,(char *)local_e8,0x7f);
          }
          tagGAME_DB_SEND_PACKAGE::tagGAME_DB_SEND_PACKAGE(&local_24c);
          local_24c.auction_id._4_4_ = *(undefined4 *)((int)auctionId + 4);
          local_24c.auction_id._0_4_ = (undefined4)*auctionId;
          local_24c.owner_id = local_38->owner_id;
          local_24c.receiver = local_34;
          local_24c.money = local_30;
          local_24c.item_info.seal = false;
          local_24c.item_info.item_id = 0;
          local_24c.item_info.field_2.uniItemAttr = '\0';
          local_24c.item_info.add_info = 0;
          local_24c.item_info.endurance = 0;
          local_24c.item_info.extendInfo = 0;
          local_24c.item_info.abilityType_ = '\0';
          local_24c.item_info.abilityValue_ = 0;
          pSVar9 = Auction::GetItemInfo(this->mpAuction,(local_38->item_info).item_id);
          local_18 = (uint)pSVar9->category_;
          bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_18);
          if (bVar2) {
            pacVar10 = (char (*) [255])
                       Auction::GetAvatarColorName(this->mpAuction,(local_38->item_info).add_info);
          }
          else {
            pacVar10 = LETTER_TEXT + 7;
          }
          if (*(int *)&(local_38->_reg_roi_category_key).field_0 == 0 &&
              *(int *)((int)&(local_38->_reg_roi_category_key).field_0 + 4) == 0) {
            Auction::GetItemInfo(this->mpAuction,(local_38->item_info).item_id);
            ptVar11 = (tagAUCTION_DB_UPPER_BIDDING *)std::string::c_str();
          }
          else {
            ptVar11 = local_e8;
          }
          snprintf(local_24c.letter_text,0xff,LETTER_TEXT[0],ptVar11,pacVar10);
          sVar6 = strlen(local_24c.letter_text);
          local_24c.letter_text_length = (ushort)sVar6;
          local_24c.temp_item_id = (local_38->item_info).item_id;
          pCVar7 = nsl::DataPools::getCommonDataPool
                             (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_14 = nsl::CommonDataPool::createMessage(pCVar7,3);
          local_10 = nsl::Message::getCellFromMessage(local_14);
          nsl::CMsgCell::operator<<(local_10,&local_24c.super_DBTR_HEADER);
          pNVar8 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
          nsl::NSLDBThread::PushTransaction(pNVar8,local_14);
        }
        local_3c = 0;
      }
    }
  }
  else {
    local_3c = 0x24;
  }
  return local_3c;
}

// Address: 0x8052e0c
// Name: AuctionDictionary::ProcessMostRecentExpireItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:1368
// Evidence: ev_6d5d66005bdce318c62b3a961acd08d7ffc1439321028427eeba30cf40982a3f
/* WARNING: Type propagation algorithm not settling */
/* DWARF original prototype: int ProcessMostRecentExpireItem(AuctionDictionary * this, bool *
   one_processing, int auction_type) */

int __thiscall
AuctionDictionary::ProcessMostRecentExpireItem
          (AuctionDictionary *this,bool *one_processing,int auction_type)

{
  bool bVar1;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar2;
  char *pcVar3;
  TraceLog *this_00;
  int local_34;
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  local_30;
  _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_18;
  _Rb_tree_color local_14;
  AuctionDictionaryData *local_10;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: ExpireTimeDictionaryData * ptr_etdata@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_addata@[???]
                       Unresolved local var: long time_now@[???] */
  local_14 = _S_red;
  if (auction_type == 0) {
    local_14 = ExpireTimeDictionary::PeekMostRecentExpireItem
                         (&this->mExprTimeDic,
                          (ExpireTimeDictionaryData **)&local_30._M_t._M_impl._M_node_count);
  }
  else if (auction_type == 1) {
    local_14 = ExpireTimeDictionary::PeekMostRecentExpireItem
                         (&this->mExprTimeDicForSystemAuction,
                          (ExpireTimeDictionaryData **)&local_30._M_t._M_impl._M_node_count);
  }
  else {
    local_14 = 0x32;
  }
  if (local_14 != _S_red) {
    return local_14;
  }
  local_30._M_t._M_impl._M_header._M_right = (_Base_ptr)0x0;
  time((time_t *)&local_30._M_t._M_impl._M_header._M_right);
  if (*(int *)local_30._M_t._M_impl._M_node_count < (int)local_30._M_t._M_impl._M_header._M_right) {
                    /* Unresolved local var: __int64 au_id@[???] */
    *one_processing = true;
    local_30._M_t._M_impl._M_header._M_parent =
         *(_Base_ptr *)(local_30._M_t._M_impl._M_node_count + 8);
    local_30._M_t._M_impl._M_header._M_color = *(int *)(local_30._M_t._M_impl._M_node_count + 4);
    if (auction_type == 0) {
      ExpireTimeDictionary::PopMostRecentExpireItem(&this->mExprTimeDic);
    }
    else {
      if (auction_type != 1) {
        return 0x32;
      }
      ExpireTimeDictionary::PopMostRecentExpireItem(&this->mExprTimeDicForSystemAuction);
    }
    if (local_30._M_t._M_impl._M_header._M_color != _S_red ||
        local_30._M_t._M_impl._M_header._M_parent != (_Base_ptr)0x0) {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???]
                       Unresolved local var: int charge_point@[???] */
      std::
      map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
      ::find(&local_30,(ulonglong *)&this->mAuctionDicTable);
      std::
      map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
      ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
             *)&local_18);
      bVar1 = std::
              _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
              ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                            *)&local_30,&local_18);
      if (!bVar1) {
        return 0x24;
      }
      ppVar2 = std::
               _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
               ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                             *)&local_30);
      local_10 = ppVar2->second;
      local_34 = 0;
      local_14 = makeSuccessfulBid(this,CONCAT44(local_30._M_t._M_impl._M_header._M_parent,
                                                 local_30._M_t._M_impl._M_header._M_color),local_10,
                                   false,&local_34);
      if (local_14 != _S_red) {
        pcVar3 = nsl::GetErrorStr(local_14);
        this_00 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog(this_00,7,"makeSuccessfulBid() failed. %s",pcVar3);
        return local_14;
      }
    }
  }
  return _S_red;
}

// Address: 0x8052fd8
// Name: AuctionDictionary::makeSuccessfulBid
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:1501
// Evidence: ev_0364cc4ed8edfb64a95588b796d2ee49196b285d21fe5145c6b92101fc096097
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int makeSuccessfulBid(AuctionDictionary * this, __int64 auctionId,
   AuctionDictionaryData * pAucDicData, bool isInstantBuying, int * charge_point) */

int __thiscall
AuctionDictionary::makeSuccessfulBid
          (AuctionDictionary *this,__int64 auctionId,AuctionDictionaryData *pAucDicData,
          bool isInstantBuying,int *charge_point)

{
  double dVar1;
  bool bVar2;
  uchar uVar3;
  uchar itemUpgradeValue;
  CommonDataPool *pCVar4;
  NSLDBThread *pNVar5;
  Auction *pAVar6;
  PAY_TYPE PVar7;
  STItemInfo *pSVar8;
  char (*pacVar9) [255];
  undefined4 uVar10;
  size_t sVar11;
  char (*pacVar12) [255];
  undefined4 uVar13;
  char *pcVar14;
  ulong uVar15;
  char *pcVar16;
  TraceLog *pTVar17;
  size_t sVar18;
  int in_GS_OFFSET;
  double dVar19;
  __int64 _Var20;
  undefined8 local_7b4;
  tagGAME_DB_SEND_PACKAGE_BY_EXPIRE local_79e;
  tagGAME_DB_SEND_PACKAGE_BY_EXPIRE local_4bf;
  tagAUCTION_DB_EXPIRE_HISTORY local_1e0;
  char local_160 [128];
  ROI_AverageKey local_e0;
  int local_c8;
  ROI_AverageKey local_c4;
  tagAUCTION_DB_DELETE_ITEM local_a9;
  DWORD local_8c;
  int local_88;
  int local_84;
  EnumAuctionItemType local_80;
  uint local_7c;
  Message *local_78;
  CMsgCell *local_74;
  int local_70;
  uint local_6c;
  uint local_68;
  double local_64;
  double local_5c;
  undefined1 local_4d;
  double local_4c;
  uint local_40;
  Message *local_3c;
  CMsgCell *local_38;
  int local_34;
  uint local_30;
  Message *local_2c;
  CMsgCell *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: int price@[???]
                       Unresolved local var: int commission@[???]
                       Unresolved local var: EnumAuctionItemType item_type@[???]
                       Unresolved local var: int item_category@[???] */
  local_8c = 0;
  local_88 = 0;
  if ((!isInstantBuying) && (pAucDicData->buyer_id != -1)) {
    local_7b4 = auctionId;
    local_8c = CharacterDictionary::SubAuctionId(&this->mBidderDic,pAucDicData->buyer_id,auctionId);
    auctionId = local_7b4;
    if (local_8c != 0) {
      return local_8c;
    }
  }
  local_7b4 = auctionId;
  local_8c = CharacterDictionary::SubAuctionId(&this->mRegisterDic,pAucDicData->owner_id,auctionId);
  if (local_8c == 0) {
                    /* Unresolved local var: DBTR_AUCTION_DB_DELETE_ITEM dbtr_delete_item@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
    tagAUCTION_DB_DELETE_ITEM::tagAUCTION_DB_DELETE_ITEM(&local_a9);
    local_a9.auction_id = local_7b4;
    pCVar4 = nsl::DataPools::getCommonDataPool
                       (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_78 = nsl::CommonDataPool::createMessage(pCVar4,3);
    local_74 = nsl::Message::getCellFromMessage(local_78);
    nsl::CMsgCell::operator<<(local_74,&local_a9.super_DBTR_HEADER);
    pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    nsl::NSLDBThread::PushTransaction(pNVar5,local_78);
    local_84 = 0;
    if (pAucDicData->buyer_id == -1) {
                    /* Unresolved local var: char[128] _itemName@[???] */
      if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 != 0 ||
          *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) != 0) {
        GetRandomOptionName(&pAucDicData->item_info,local_160,0x7f);
      }
                    /* Unresolved local var: DBTR_GAME_DB_SEND_PACKAGE_BY_EXPIRE
                       dbtr_expire_package@[???]
                       Unresolved local var: int item_category@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
      tagGAME_DB_SEND_PACKAGE_BY_EXPIRE::tagGAME_DB_SEND_PACKAGE_BY_EXPIRE(&local_79e);
      local_79e.package_type = '\0';
      local_79e.b_exist_buyer = false;
      local_79e.send_to_owner.owner_id = pAucDicData->owner_id;
      local_79e.send_to_owner.receiver = pAucDicData->owner_id;
      local_79e.send_to_owner.money = 10000;
      local_79e.send_to_owner.item_info._0_4_ = *(undefined4 *)&pAucDicData->item_info;
      local_79e.send_to_owner.item_info._4_4_ =
           *(undefined4 *)((int)&(pAucDicData->item_info).item_id + 3);
      local_79e.send_to_owner.item_info._8_4_ =
           *(undefined4 *)((int)&(pAucDicData->item_info).add_info + 2);
      local_79e.send_to_owner.item_info.extendInfo = (pAucDicData->item_info).extendInfo;
      local_79e.send_to_owner.item_info.abilityType_ = (pAucDicData->item_info).abilityType_;
      local_79e.send_to_owner.item_info.abilityValue_ = (pAucDicData->item_info).abilityValue_;
      local_79e.send_to_owner.item_info.guid_.data_[0] = (pAucDicData->item_info).guid_.data_[0];
      local_79e.send_to_owner.item_info.guid_.data_._1_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 1);
      local_79e.send_to_owner.item_info.guid_.data_._5_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 5);
      local_79e.send_to_owner.item_info._28_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 9);
      local_79e.send_to_owner.item_info.random_option_.option_._3_4_ =
           *(undefined4 *)((pAucDicData->item_info).random_option_.option_ + 1);
      local_79e.send_to_owner.item_info.random_option_._7_4_ =
           *(undefined4 *)&(pAucDicData->item_info).random_option_.option_[2].first_value_;
      local_79e.send_to_owner.item_info._40_4_ =
           *(undefined4 *)&(pAucDicData->item_info).random_option_.modify_option_.first_value_;
      local_79e.send_to_owner.item_info.reserved_capacity.reserved_1[0] =
           (pAucDicData->item_info).reserved_capacity.reserved_1[0];
      local_79e.send_to_owner.item_info.reserved_capacity.reserved_1[1] =
           (pAucDicData->item_info).reserved_capacity.reserved_1[1];
      local_79e.send_to_owner.item_info.reserved_capacity.reserved_2 =
           (pAucDicData->item_info).reserved_capacity.reserved_2;
      local_79e.send_to_owner.auction_id = local_7b4;
      pSVar8 = Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
      local_30 = (uint)pSVar8->category_;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_30);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName
                              (this->mpAuction,local_79e.send_to_buyer.item_info.add_info);
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        Auction::GetItemInfo
                  (this->mpAuction,
                   CONCAT22((short)(CONCAT13(local_79e.send_to_owner.item_info.item_id._3_1_,
                                             (undefined3)local_79e.send_to_owner.item_info.item_id)
                                   >> 0x10),(short)local_79e.send_to_owner.item_info.item_id));
        uVar10 = std::string::c_str();
        snprintf(local_79e.send_to_owner.letter_text,0xff,LETTER_TEXT[3],0xff,uVar10,pacVar9);
      }
      else {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_30);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName
                              (this->mpAuction,local_79e.send_to_buyer.item_info.add_info);
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
            *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
          Auction::GetItemInfo
                    (this->mpAuction,
                     CONCAT22((short)(CONCAT13(local_79e.send_to_owner.item_info.item_id._3_1_,
                                               (undefined3)local_79e.send_to_owner.item_info.item_id
                                              ) >> 0x10),
                              (short)local_79e.send_to_owner.item_info.item_id));
          pcVar16 = (char *)std::string::c_str();
        }
        else {
          pcVar16 = local_160;
        }
        snprintf(local_79e.send_to_owner.letter_text,0xff,LETTER_TEXT[3],0xff,pcVar16,pacVar9);
      }
      local_79e.send_to_owner.temp_item_id =
           CONCAT13(local_79e.send_to_owner.item_info.item_id._3_1_,
                    (undefined3)local_79e.send_to_owner.item_info.item_id);
      sVar11 = strlen(local_79e.send_to_owner.letter_text);
      local_79e.send_to_owner.letter_text_length = (ushort)sVar11;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (((PVar7 == PAY_TYPE_POINT) && (0x28d287 < (pAucDicData->item_info).item_id)) &&
         ((pAucDicData->item_info).item_id < 0x28d294)) {
        local_79e.send_to_owner.money = 0;
      }
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (((PVar7 == PAY_TYPE_POINT) && (0x28d287 < (pAucDicData->item_info).item_id)) &&
         ((pAucDicData->item_info).item_id < 0x28d29a)) {
        local_79e.send_to_owner.money = 0;
      }
      pCVar4 = nsl::DataPools::getCommonDataPool
                         (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_2c = nsl::CommonDataPool::createMessage(pCVar4,3);
      local_28 = nsl::Message::getCellFromMessage(local_2c);
      nsl::CMsgCell::operator<<(local_28,&local_79e.super_DBTR_HEADER);
      pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
      nsl::NSLDBThread::PushTransaction(pNVar5,local_2c);
    }
    else {
                    /* Unresolved local var: int money@[???]
                       Unresolved local var: int send_money@[???]
                       Unresolved local var: int category@[???]
                       Unresolved local var: ROI_AverageKey _temp_roi_average_key@[???] */
      if (isInstantBuying) {
        local_70 = pAucDicData->instant_price;
      }
      else {
        local_70 = pAucDicData->price;
      }
      bVar2 = Auction::IsPrivateStoreOpen(this->mpAuction,pAucDicData->owner_id);
      if (bVar2) {
        if (pAucDicData->owner_type == '\x01') {
          dVar1 = (double)local_70;
          dVar19 = Auction::GetVIPCommission(this->mpAuction);
          local_84 = (int)ROUND(dVar19 * (dVar1 / 100.0));
        }
        else {
          dVar1 = (double)local_70;
          dVar19 = Auction::GetCommission(this->mpAuction);
          local_84 = (int)ROUND(dVar19 * (dVar1 / 100.0));
        }
      }
      else {
        pAVar6 = G_Auction();
        PVar7 = Auction::GetPayType(pAVar6);
        if (PVar7 == PAY_TYPE_POINT) {
                    /* Unresolved local var: double BasicCommission@[???]
                       Unresolved local var: double VipCommission@[???]
                       Unresolved local var: int AvePrice@[???]
                       Unresolved local var: ROI_AverageKey roiAverageKey@[???]
                       Unresolved local var: char itemRefineValue@[???] */
          local_64 = 5.0;
          local_5c = 2.0;
          local_c8 = 0;
          ROI_AverageKey::ROI_AverageKey(&local_e0);
          local_4d = 0;
          uVar3 = DnfItemInfo::GetUpgradeValue(&pAucDicData->item_info);
          uVar15 = DnfItemInfo::GetItemId(&pAucDicData->item_info);
          GetAveragePrice(this,uVar15,uVar3,&local_e0,'\0',&local_c8);
          if (local_c8 == 0) {
            if (pAucDicData->owner_type == '\x01') {
              local_84 = (int)ROUND(local_5c);
            }
            else {
              local_84 = (int)ROUND(local_64);
            }
          }
          else {
                    /* Unresolved local var: double PriceRate@[???] */
            local_4c = (double)local_70 / (double)local_c8;
            if (1.5 <= local_4c) {
              if ((local_4c < 1.5) || (1.6 <= local_4c)) {
                if ((local_4c < 1.6) || (1.7 <= local_4c)) {
                  if ((local_4c < 1.7) || (1.8 <= local_4c)) {
                    local_84 = 0x50;
                  }
                  else {
                    local_84 = 0x32;
                  }
                }
                else {
                  local_84 = 0x32;
                }
              }
              else {
                local_84 = 0x32;
              }
            }
            else if (pAucDicData->owner_type == '\x01') {
              local_84 = (int)ROUND(local_5c);
            }
            else {
              local_84 = (int)ROUND(local_64);
            }
          }
          local_84 = (int)ROUND((double)local_84 * ((double)local_70 / 100.0));
        }
        else if (pAucDicData->owner_type == '\x01') {
          dVar1 = (double)local_70;
          dVar19 = Auction::GetVIPCommission(this->mpAuction);
          local_84 = (int)ROUND(dVar19 * (dVar1 / 100.0));
        }
        else {
          dVar1 = (double)local_70;
          dVar19 = Auction::GetCommission(this->mpAuction);
          local_84 = (int)ROUND(dVar19 * (dVar1 / 100.0));
        }
      }
      local_6c = 0;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        local_6c = local_70 - local_84;
      }
      else {
        local_6c = (local_70 - local_84) + 10000;
      }
                    /* Unresolved local var: char[128] _itemName@[???]
                       Unresolved local var: DBTR_GAME_DB_SEND_PACKAGE_BY_EXPIRE
                       dbtr_expire_package@[???]
                       Unresolved local var: int item_category@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
      if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 != 0 ||
          *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) != 0) {
        GetRandomOptionName(&pAucDicData->item_info,local_160,0x7f);
      }
      tagGAME_DB_SEND_PACKAGE_BY_EXPIRE::tagGAME_DB_SEND_PACKAGE_BY_EXPIRE(&local_4bf);
      local_4bf.package_type = isInstantBuying;
      local_4bf.b_exist_buyer = true;
      local_4bf.send_to_buyer.owner_id = pAucDicData->owner_id;
      local_4bf.send_to_buyer.receiver = pAucDicData->buyer_id;
      local_4bf.send_to_buyer.money = 0;
      local_4bf.send_to_buyer.item_info._0_4_ = *(undefined4 *)&pAucDicData->item_info;
      uVar10 = *(undefined4 *)((int)&(pAucDicData->item_info).item_id + 3);
      local_4bf.send_to_buyer.item_info.item_id._3_1_ = (undefined1)uVar10;
      local_4bf.send_to_buyer.item_info.field_2.uniItemAttr = (uchar)((uint)uVar10 >> 8);
      local_4bf.send_to_buyer.item_info.add_info._0_2_ = (undefined2)((uint)uVar10 >> 0x10);
      uVar10 = *(undefined4 *)((int)&(pAucDicData->item_info).add_info + 2);
      local_4bf.send_to_buyer.item_info.add_info._2_2_ = (undefined2)uVar10;
      local_4bf.send_to_buyer.item_info.endurance = (ushort)((uint)uVar10 >> 0x10);
      local_4bf.send_to_buyer.item_info.extendInfo = (pAucDicData->item_info).extendInfo;
      local_4bf.send_to_buyer.item_info.abilityType_ = (pAucDicData->item_info).abilityType_;
      local_4bf.send_to_buyer.item_info.abilityValue_ = (pAucDicData->item_info).abilityValue_;
      local_4bf.send_to_buyer.item_info.guid_.data_[0] = (pAucDicData->item_info).guid_.data_[0];
      local_4bf.send_to_buyer.item_info.guid_.data_._1_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 1);
      local_4bf.send_to_buyer.item_info.guid_.data_._5_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 5);
      local_4bf.send_to_buyer.item_info._28_4_ =
           *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 9);
      local_4bf.send_to_buyer.item_info.random_option_.option_._3_4_ =
           *(undefined4 *)((pAucDicData->item_info).random_option_.option_ + 1);
      local_4bf.send_to_buyer.item_info.random_option_._7_4_ =
           *(undefined4 *)&(pAucDicData->item_info).random_option_.option_[2].first_value_;
      local_4bf.send_to_buyer.item_info._40_4_ =
           *(undefined4 *)&(pAucDicData->item_info).random_option_.modify_option_.first_value_;
      local_4bf.send_to_buyer.item_info.reserved_capacity.reserved_1[0] =
           (pAucDicData->item_info).reserved_capacity.reserved_1[0];
      local_4bf.send_to_buyer.item_info.reserved_capacity.reserved_1[1] =
           (pAucDicData->item_info).reserved_capacity.reserved_1[1];
      local_4bf.send_to_buyer.item_info.reserved_capacity.reserved_2 =
           (pAucDicData->item_info).reserved_capacity.reserved_2;
      local_4bf.send_to_owner.auction_id = local_7b4;
      pSVar8 = Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
      local_40 = (uint)pSVar8->category_;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName
                              (this->mpAuction,
                               CONCAT22(local_4bf.send_to_buyer.item_info.add_info._2_2_,
                                        (undefined2)local_4bf.send_to_buyer.item_info.add_info));
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        Auction::GetItemInfo
                  (this->mpAuction,
                   CONCAT22((short)(CONCAT13(local_4bf.send_to_buyer.item_info.item_id._3_1_,
                                             (undefined3)local_4bf.send_to_buyer.item_info.item_id)
                                   >> 0x10),(short)local_4bf.send_to_buyer.item_info.item_id));
        uVar10 = std::string::c_str();
        snprintf(local_4bf.send_to_buyer.letter_text,0xff,LETTER_TEXT[2],0xff,uVar10,pacVar9);
      }
      else {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName
                              (this->mpAuction,
                               CONCAT22(local_4bf.send_to_buyer.item_info.add_info._2_2_,
                                        (undefined2)local_4bf.send_to_buyer.item_info.add_info));
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
            *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
          Auction::GetItemInfo
                    (this->mpAuction,
                     CONCAT22((short)(CONCAT13(local_4bf.send_to_buyer.item_info.item_id._3_1_,
                                               (undefined3)local_4bf.send_to_buyer.item_info.item_id
                                              ) >> 0x10),
                              (short)local_4bf.send_to_buyer.item_info.item_id));
          pcVar16 = (char *)std::string::c_str();
        }
        else {
          pcVar16 = local_160;
        }
        snprintf(local_4bf.send_to_buyer.letter_text,0xff,LETTER_TEXT[2],0xff,pcVar16,pacVar9);
      }
      local_4bf.send_to_buyer.temp_item_id =
           CONCAT13(local_4bf.send_to_buyer.item_info.item_id._3_1_,
                    (undefined3)local_4bf.send_to_buyer.item_info.item_id);
      sVar11 = strlen(local_4bf.send_to_buyer.letter_text);
      local_4bf.send_to_buyer.letter_text_length = (ushort)sVar11;
      local_4bf.send_to_owner.owner_id = pAucDicData->owner_id;
      local_4bf.send_to_owner.receiver = pAucDicData->owner_id;
      local_4bf.send_to_owner.money = local_6c;
      local_4bf.send_to_owner.item_info.seal = false;
      local_4bf.send_to_owner.item_info.item_id = 0;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        local_4bf.send_to_owner.money = 0;
      }
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        local_4bf.send_to_owner.money = local_6c;
        local_4bf.send_to_owner.item_info.item_id = 0x28eba2;
      }
      else {
        local_4bf.send_to_owner.item_info.item_id = 0;
      }
      local_4bf.send_to_owner.item_info.field_2.uniItemAttr = '\0';
      local_4bf.send_to_owner.item_info.add_info = 0;
      local_4bf.send_to_owner.item_info.endurance = 0;
      local_4bf.send_to_owner.item_info.extendInfo = 0;
      local_4bf.send_to_owner.item_info.abilityType_ = '\0';
      local_4bf.send_to_owner.item_info.abilityValue_ = 0;
      pAVar6 = G_Auction();
      PVar7 = Auction::GetPayType(pAVar6);
      if (PVar7 == PAY_TYPE_POINT) {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
        uVar10 = std::string::c_str();
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar12 = (char (*) [255])
                     Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
        }
        else {
          pacVar12 = LETTER_TEXT + 7;
        }
        Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
        uVar13 = std::string::c_str();
        snprintf(local_4bf.send_to_owner.letter_text,0xff,LETTER_TEXT[8],0xff,uVar13,pacVar12,
                 local_70,local_84,uVar10,pacVar9,local_6c);
        *charge_point = local_6c;
      }
      else {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar9 = (char (*) [255])
                    Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
        }
        else {
          pacVar9 = LETTER_TEXT + 7;
        }
        if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
            *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
          Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
          pcVar16 = (char *)std::string::c_str();
        }
        else {
          pcVar16 = local_160;
        }
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,local_40);
        if (bVar2) {
          pacVar12 = (char (*) [255])
                     Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
        }
        else {
          pacVar12 = LETTER_TEXT + 7;
        }
        if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
            *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
          Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
          pcVar14 = (char *)std::string::c_str();
        }
        else {
          pcVar14 = local_160;
        }
        snprintf(local_4bf.send_to_owner.letter_text,0xff,LETTER_TEXT[1],0xff,pcVar14,pacVar12,
                 local_70,10000,local_84,pcVar16,pacVar9,local_6c);
      }
      sVar11 = strlen(local_4bf.send_to_owner.letter_text);
      local_4bf.send_to_owner.letter_text_length = (ushort)sVar11;
      local_4bf.send_to_owner.temp_item_id = (pAucDicData->item_info).item_id;
      pCVar4 = nsl::DataPools::getCommonDataPool
                         (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
      local_3c = nsl::CommonDataPool::createMessage(pCVar4,3);
      local_38 = nsl::Message::getCellFromMessage(local_3c);
      nsl::CMsgCell::operator<<(local_38,&local_4bf.super_DBTR_HEADER);
      pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
      nsl::NSLDBThread::PushTransaction(pNVar5,local_3c);
      if (isInstantBuying) {
        local_88 = pAucDicData->instant_price;
      }
      else {
        local_88 = pAucDicData->price;
      }
      pSVar8 = Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
      local_68 = (uint)pSVar8->category_;
      bVar2 = Auction::IsStackableCategory(this->mpAuction,pSVar8->category_);
      if (bVar2) {
        if ((pAucDicData->item_info).add_info != 0) {
          local_88 = local_88 / (pAucDicData->item_info).add_info;
        }
        if (local_88 < 1) {
          local_88 = 1;
        }
      }
      ROI_AverageKey::ROI_AverageKey(&local_c4);
      local_c4.baseItem_index = DnfItemInfo::GetItemId(&pAucDicData->item_info);
      local_c4.option_category.field_0._high_category_key._0_4_ =
           *(undefined4 *)&(pAucDicData->_reg_roi_category_key).field_0;
      local_c4.option_category.field_0._high_category_key._4_4_ =
           *(undefined4 *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4);
      local_c4.option_category.field_1 = (pAucDicData->_reg_roi_category_key).field_1;
                    /* Unresolved local var: int i@[???] */
      for (local_34 = 0; local_34 < 3; local_34 = local_34 + 1) {
        *(ushort *)((int)&local_c4.field_2 + local_34 * 2) =
             (ushort)(pAucDicData->item_info).random_option_.option_[local_34].option_index_;
      }
      std::sort<short_int*>
                ((short *)&local_c4.field_2.option_index_key,(short *)((int)&local_c4.field_2 + 6));
      uVar3 = UpgradeSeparateInfo::GetUpgradeSeparate(&(pAucDicData->item_info).separate_info);
      itemUpgradeValue = DnfItemInfo::GetUpgradeValue(&pAucDicData->item_info);
      uVar15 = DnfItemInfo::GetItemId(&pAucDicData->item_info);
      local_8c = Auction::AddItemAveragePrice
                           (this->mpAuction,uVar15,itemUpgradeValue,local_88,0,&local_c4,uVar3,false
                           );
    }
                    /* Unresolved local var: DBTR_AUCTION_DB_EXPIRE_HISTORY dbtr_history@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
    tagAUCTION_DB_EXPIRE_HISTORY::tagAUCTION_DB_EXPIRE_HISTORY(&local_1e0);
    local_1e0.expire_time = pAucDicData->expire_time;
    local_1e0.event_type = isInstantBuying;
    local_1e0.owner_id = pAucDicData->owner_id;
    local_1e0.buyer_id = pAucDicData->buyer_id;
    if (isInstantBuying) {
      local_1e0.price = pAucDicData->instant_price;
    }
    else {
      local_1e0.price = pAucDicData->price;
    }
    local_1e0.item_info._0_4_ = *(undefined4 *)&pAucDicData->item_info;
    local_1e0.item_info._4_4_ = *(undefined4 *)((int)&(pAucDicData->item_info).item_id + 3);
    local_1e0.item_info._8_4_ = *(undefined4 *)((int)&(pAucDicData->item_info).add_info + 2);
    local_1e0.item_info.extendInfo = (pAucDicData->item_info).extendInfo;
    local_1e0.item_info.abilityType_ = (pAucDicData->item_info).abilityType_;
    local_1e0.item_info.abilityValue_ = (pAucDicData->item_info).abilityValue_;
    local_1e0.item_info.guid_.data_[0] = (pAucDicData->item_info).guid_.data_[0];
    local_1e0.item_info.guid_.data_._1_4_ =
         *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 1);
    local_1e0.item_info.guid_.data_._5_4_ =
         *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 5);
    local_1e0.item_info._28_4_ = *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 9);
    local_1e0.item_info.random_option_.option_._3_4_ =
         *(undefined4 *)((pAucDicData->item_info).random_option_.option_ + 1);
    local_1e0.item_info.random_option_._7_4_ =
         *(undefined4 *)&(pAucDicData->item_info).random_option_.option_[2].first_value_;
    local_1e0.item_info._40_4_ =
         *(undefined4 *)&(pAucDicData->item_info).random_option_.modify_option_.first_value_;
    local_1e0.item_info.reserved_capacity.reserved_1[0] =
         (pAucDicData->item_info).reserved_capacity.reserved_1[0];
    local_1e0.item_info.reserved_capacity.reserved_1[1] =
         (pAucDicData->item_info).reserved_capacity.reserved_1[1];
    local_1e0.item_info.reserved_capacity.reserved_2 =
         (pAucDicData->item_info).reserved_capacity.reserved_2;
    local_1e0.unit_price = pAucDicData->unit_price;
    local_1e0._reg_roi_category_key.field_0._high_category_key._0_4_ =
         *(undefined4 *)&(pAucDicData->_reg_roi_category_key).field_0;
    local_1e0._reg_roi_category_key.field_0._high_category_key._4_4_ =
         *(undefined4 *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4);
    local_1e0._reg_roi_category_key.field_1 = (pAucDicData->_reg_roi_category_key).field_1;
    local_1e0.auction_id = local_7b4;
    pAVar6 = G_Auction();
    PVar7 = Auction::GetPayType(pAVar6);
    if (PVar7 == PAY_TYPE_POINT) {
      local_1e0.commission = local_84;
      local_1e0.owner_type = pAucDicData->owner_type;
    }
    local_1e0.owner_postal_id = 0;
    local_1e0.buyer_postal_id = 0;
    pCVar4 = nsl::DataPools::getCommonDataPool
                       (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::createMessage(pCVar4,3);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_1e0.super_DBTR_HEADER);
    pNVar5 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    nsl::NSLDBThread::PushTransaction(pNVar5,local_24);
    local_8c = Search::Delete(&this->mpAuction->mSearch,local_7b4);
    _Var20 = local_7b4;
    uVar13 = local_7b4._4_4_;
    uVar10 = (undefined4)local_7b4;
    pcVar16 = nsl::GetErrorStr(local_8c);
    pTVar17 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar17,5,"Delete at Search module result:%s, auction_id:%llu",5,pcVar16,uVar10,
               uVar13);
    if (local_8c == 0) {
      sVar18 = std::
               map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
               ::erase(&this->mAuctionDicTable,&local_7b4);
      uVar13 = local_7b4._4_4_;
      uVar10 = (undefined4)local_7b4;
      if (sVar18 == 0) {
        local_8c = 0xb;
      }
      else {
        uVar15 = (pAucDicData->item_info).item_id;
        pTVar17 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar17,5,"makeSuccessfulBid, Auction ID : %llu, Item ID : %hu is deleted.",5,
                   uVar10,uVar13,uVar15);
        local_80 = Auction::CheckItemType(this->mpAuction,(pAucDicData->item_info).item_id);
        if (local_80 == AUCTION_ITEM_TYPE_CREATURE) {
          Auction::UnregistChkMapForAvatarCreature
                    (this->mpAuction,false,(pAucDicData->item_info).add_info);
        }
        else if (local_80 == AUCTION_ITEM_TYPE_AVATAR) {
          Auction::UnregistChkMapForAvatarCreature
                    (this->mpAuction,true,(pAucDicData->item_info).add_info);
        }
        pSVar8 = Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
        local_7c = (uint)pSVar8->category_;
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,(uint)pSVar8->category_);
        if (bVar2) {
          Auction::SubAvatarEmblemInfo(this->mpAuction,(pAucDicData->item_info).add_info);
          Auction::SubAvatarExpansionInfo(this->mpAuction,(pAucDicData->item_info).add_info);
        }
        nsl::object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>::
        free(&this->mAuctionDicDataPool,pAucDicData);
        local_8c = 0;
      }
    }
    else {
      pcVar16 = nsl::GetErrorStr(local_8c);
      pTVar17 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar17,7,"Error occured while delete auction info from search module, %s",7,
                 pcVar16,(int)_Var20,(int)(_Var20 >> 0x20));
    }
  }
  else if ((!isInstantBuying) && (pAucDicData->buyer_id != -1)) {
    CharacterDictionary::AddAuctionId(&this->mBidderDic,pAucDicData->buyer_id,local_7b4);
  }
  return local_8c;
}

// Address: 0x80545ee
// Name: AuctionDictionary::GetRegistedItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2375
// Evidence: ev_21c5a514708cdca7ab1cf45027985d9482cc05f3c4f216bc71cb5823e607efbb
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int GetRegistedItemInfo(AuctionDictionary * this, int ownerId, int *
   pInOutItemNum, MyRegistedItemInfo * pOutMyRegistedItemInfoArray) */

int __thiscall
AuctionDictionary::GetRegistedItemInfo
          (AuctionDictionary *this,int ownerId,int *pInOutItemNum,
          MyRegistedItemInfo *pOutMyRegistedItemInfoArray)

{
  undefined4 uVar1;
  char cVar2;
  uint uVar3;
  uchar uVar4;
  bool bVar5;
  ushort uVar6;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar7;
  ulonglong *puVar8;
  char *__src;
  STItemInfo *pSVar9;
  MyRegistedItemInfo *pMVar10;
  undefined1 local_30 [20];
  _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_1c;
  _Rb_tree_color local_18;
  AuctionDictionaryData *local_14;
  _Base_ptr local_10;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_auc_data@[???]
                       Unresolved local var: CharacterDictionaryData * ptr_data@[???]
                       Unresolved local var: AuctionIdListIterator id_list_iter@[???] */
  local_18 = _S_red;
  __gnu_cxx::
  __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
  ::__normal_iterator((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                       *)(local_30 + 8));
  if (*pInOutItemNum == 0) {
    local_18 = 0x29;
  }
  else {
    CharacterDictionary::GetAuctionIdList
              (&this->mRegisterDic,ownerId,(CharacterDictionaryData **)(local_30 + 0xc));
    if ((_Base_ptr)local_30._12_4_ == (_Base_ptr)0x0) {
      *pInOutItemNum = 0;
    }
    else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       auc_dic_iter@[???] */
      GetRegistedItemInfo::lexical_block_0::index_cnt = 0;
      std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::begin
                ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)local_30
                );
      local_30._8_4_ = local_30._0_4_;
      std::
      _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
      ::_Rb_tree_iterator((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)(local_30 + 4));
      while( true ) {
        std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::end
                  ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
                   (local_30 + 0x10));
        bVar5 = __gnu_cxx::
                operator!=<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                          ((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                            *)(local_30 + 8),
                           (__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                            *)(local_30 + 0x10));
        if (!bVar5) break;
                    /* Unresolved local var: int check_category@[???] */
        if (*pInOutItemNum == GetRegistedItemInfo::lexical_block_0::index_cnt) {
          local_18 = 0x29;
          break;
        }
        __gnu_cxx::
        __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
        ::operator*((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                     *)(local_30 + 8));
        std::
        map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
        ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                *)local_30,(ulonglong *)&this->mAuctionDicTable);
        local_30._4_4_ = local_30._0_4_;
        std::
        map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
        ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
               *)&local_1c);
        bVar5 = std::
                _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                              *)(local_30 + 4),&local_1c);
        if (!bVar5) {
          local_18 = 0x24;
          break;
        }
        ppVar7 = std::
                 _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                               *)(local_30 + 4));
        local_14 = ppVar7->second;
        pMVar10 = pOutMyRegistedItemInfoArray + GetRegistedItemInfo::lexical_block_0::index_cnt;
        puVar8 = __gnu_cxx::
                 __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                 ::operator*((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                              *)(local_30 + 8));
        uVar1 = *(undefined4 *)((int)puVar8 + 4);
        *(int *)&pMVar10->auction_id = (int)*puVar8;
        *(undefined4 *)((int)&pMVar10->auction_id + 4) = uVar1;
        pOutMyRegistedItemInfoArray[GetRegistedItemInfo::lexical_block_0::index_cnt].price =
             local_14->price;
        pOutMyRegistedItemInfoArray[GetRegistedItemInfo::lexical_block_0::index_cnt].instant_price =
             local_14->instant_price;
        if (local_14->buyer_id == -1) {
          strncpy(pOutMyRegistedItemInfoArray[GetRegistedItemInfo::lexical_block_0::index_cnt].
                  buyer_name,"",0xd);
        }
        else {
          __src = getCharacterName(this,local_14->buyer_id);
          strncpy(pOutMyRegistedItemInfoArray[GetRegistedItemInfo::lexical_block_0::index_cnt].
                  buyer_name,__src,0xc);
        }
        uVar3 = GetRegistedItemInfo::lexical_block_0::index_cnt;
        *(undefined4 *)
         &pOutMyRegistedItemInfoArray[GetRegistedItemInfo::lexical_block_0::index_cnt].item_info =
             *(undefined4 *)&local_14->item_info;
        *(undefined4 *)((int)&pOutMyRegistedItemInfoArray[uVar3].item_info.item_id + 3) =
             *(undefined4 *)((int)&(local_14->item_info).item_id + 3);
        *(undefined4 *)((int)&pOutMyRegistedItemInfoArray[uVar3].item_info.add_info + 2) =
             *(undefined4 *)((int)&(local_14->item_info).add_info + 2);
        pOutMyRegistedItemInfoArray[uVar3].item_info.extendInfo = (local_14->item_info).extendInfo;
        uVar6 = (local_14->item_info).abilityValue_;
        cVar2 = (local_14->item_info).guid_.data_[0];
        pMVar10 = pOutMyRegistedItemInfoArray + uVar3;
        (pMVar10->item_info).abilityType_ = (local_14->item_info).abilityType_;
        (pMVar10->item_info).abilityValue_ = uVar6;
        (pMVar10->item_info).guid_.data_[0] = cVar2;
        *(undefined4 *)(pOutMyRegistedItemInfoArray[uVar3].item_info.guid_.data_ + 1) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 1);
        *(undefined4 *)(pOutMyRegistedItemInfoArray[uVar3].item_info.guid_.data_ + 5) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 5);
        *(undefined4 *)(pOutMyRegistedItemInfoArray[uVar3].item_info.guid_.data_ + 9) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 9);
        *(undefined4 *)(pOutMyRegistedItemInfoArray[uVar3].item_info.random_option_.option_ + 1) =
             *(undefined4 *)((local_14->item_info).random_option_.option_ + 1);
        *(undefined4 *)
         &pOutMyRegistedItemInfoArray[uVar3].item_info.random_option_.option_[2].first_value_ =
             *(undefined4 *)&(local_14->item_info).random_option_.option_[2].first_value_;
        *(undefined4 *)
         &pOutMyRegistedItemInfoArray[uVar3].item_info.random_option_.modify_option_.first_value_ =
             *(undefined4 *)&(local_14->item_info).random_option_.modify_option_.first_value_;
        pOutMyRegistedItemInfoArray[uVar3].item_info.reserved_capacity.reserved_1[0] =
             (local_14->item_info).reserved_capacity.reserved_1[0];
        pOutMyRegistedItemInfoArray[uVar3].item_info.reserved_capacity.reserved_1[1] =
             (local_14->item_info).reserved_capacity.reserved_1[1];
        pOutMyRegistedItemInfoArray[uVar3].item_info.reserved_capacity.reserved_2 =
             (local_14->item_info).reserved_capacity.reserved_2;
        uVar3 = GetRegistedItemInfo::lexical_block_0::index_cnt;
        uVar4 = getExpiringTime(this,local_14->expire_time,0);
        pOutMyRegistedItemInfoArray[uVar3].expire_time = uVar4;
        pSVar9 = Auction::GetItemInfo
                           (this->mpAuction,
                            pOutMyRegistedItemInfoArray
                            [GetRegistedItemInfo::lexical_block_0::index_cnt].item_info.item_id);
        uVar3 = GetRegistedItemInfo::lexical_block_0::index_cnt;
        local_10 = (_Base_ptr)(uint)pSVar9->category_;
        uVar4 = DnfItemInfo::getAbilityType(&local_14->item_info);
        pOutMyRegistedItemInfoArray[uVar3].item_info.abilityType_ = uVar4;
        uVar3 = GetRegistedItemInfo::lexical_block_0::index_cnt;
        uVar6 = DnfItemInfo::getAbilityValue(&local_14->item_info);
        pOutMyRegistedItemInfoArray[uVar3].item_info.abilityValue_ = uVar6;
        GetRegistedItemInfo::lexical_block_0::index_cnt =
             GetRegistedItemInfo::lexical_block_0::index_cnt + 1;
        __gnu_cxx::
        __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
        ::operator++((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                      *)(local_30 + 8));
      }
      *pInOutItemNum = GetRegistedItemInfo::lexical_block_0::index_cnt;
    }
  }
  return local_18;
}

// Address: 0x8054924
// Name: AuctionDictionary::getExpiringTime
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2460
// Evidence: ev_e07375b4a7059b9ec715e564dc417ee7de7cc52ce3b0739f6ab6f3496105871f
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: uchar getExpiringTime(AuctionDictionary * this, long expirationTime,
   long nowTime) */

uchar __thiscall
AuctionDictionary::getExpiringTime(AuctionDictionary *this,long expirationTime,long nowTime)

{
  uchar uVar1;
  __int64 _Var2;
  undefined4 local_18;
  undefined4 local_14;
  undefined4 local_10;
  
                    /* Unresolved local var: long now_time@[???] */
  local_18 = nowTime;
  if (nowTime == 0) {
                    /* Unresolved local var: __int64 current_tick_in_millisecond@[???] */
    _Var2 = nsl::ServiceFactory::getTick(nsl::pApp);
    local_14 = (undefined4)_Var2;
    local_10 = (undefined4)(_Var2 >> 0x20);
    local_18 = __udivdi3(local_14,local_10,1000,0);
  }
  if (expirationTime - local_18 < 0xe11) {
    uVar1 = '\x01';
  }
  else {
    uVar1 = (char)((expirationTime - local_18) / 0xe10) + '\x01';
  }
  return uVar1;
}

// Address: 0x80549b0
// Name: AuctionDictionary::GetBiddingInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2487
// Evidence: ev_036168d5bedbfbacf1155b61aa591c14cfb02c051664ec5056f985d788fea24e
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int GetBiddingInfo(AuctionDictionary * this, int buyerId, int *
   pInOutItemNum, MyBiddingItemInfo * pOutMyBiddingItemInfoArray) */

int __thiscall
AuctionDictionary::GetBiddingInfo
          (AuctionDictionary *this,int buyerId,int *pInOutItemNum,
          MyBiddingItemInfo *pOutMyBiddingItemInfoArray)

{
  undefined4 uVar1;
  char cVar2;
  uint uVar3;
  uchar uVar4;
  bool bVar5;
  ushort uVar6;
  int iVar7;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar8;
  ulonglong *puVar9;
  char *__src;
  STItemInfo *pSVar10;
  MyBiddingItemInfo *pMVar11;
  undefined1 local_30 [20];
  _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_1c;
  _Rb_tree_color local_18;
  AuctionDictionaryData *local_14;
  _Base_ptr local_10;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: CharacterDictionaryData * ptr_data@[???]
                       Unresolved local var: AuctionIdListIterator id_list_iter@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_auc_data@[???] */
  local_18 = _S_red;
  __gnu_cxx::
  __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
  ::__normal_iterator((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                       *)(local_30 + 8));
  if (*pInOutItemNum == 0) {
    iVar7 = 0x29;
  }
  else {
    CharacterDictionary::GetAuctionIdList
              (&this->mBidderDic,buyerId,(CharacterDictionaryData **)(local_30 + 0xc));
    if ((_Base_ptr)local_30._12_4_ == (_Base_ptr)0x0) {
      *pInOutItemNum = 0;
    }
    else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       auc_dic_iter@[???] */
      GetBiddingInfo::lexical_block_0::index_cnt = 0;
      std::
      _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
      ::_Rb_tree_iterator((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)(local_30 + 4));
      std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::begin
                ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)local_30
                );
      local_30._8_4_ = local_30._0_4_;
      while( true ) {
        std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::end
                  ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
                   (local_30 + 0x10));
        bVar5 = __gnu_cxx::
                operator!=<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                          ((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                            *)(local_30 + 8),
                           (__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                            *)(local_30 + 0x10));
                    /* Unresolved local var: int check_category@[???] */
        if ((!bVar5) || (*pInOutItemNum == GetBiddingInfo::lexical_block_0::index_cnt)) break;
        __gnu_cxx::
        __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
        ::operator*((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                     *)(local_30 + 8));
        std::
        map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
        ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
                *)local_30,(ulonglong *)&this->mAuctionDicTable);
        local_30._4_4_ = local_30._0_4_;
        std::
        map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
        ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
               *)&local_1c);
        bVar5 = std::
                _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                              *)(local_30 + 4),&local_1c);
        if (!bVar5) break;
        ppVar8 = std::
                 _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                               *)(local_30 + 4));
        local_14 = ppVar8->second;
        pMVar11 = pOutMyBiddingItemInfoArray + GetBiddingInfo::lexical_block_0::index_cnt;
        puVar9 = __gnu_cxx::
                 __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                 ::operator*((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                              *)(local_30 + 8));
        uVar1 = *(undefined4 *)((int)puVar9 + 4);
        *(int *)&pMVar11->auction_id = (int)*puVar9;
        *(undefined4 *)((int)&pMVar11->auction_id + 4) = uVar1;
        pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].price =
             local_14->price;
        pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].instant_price =
             local_14->instant_price;
        __src = getCharacterName(this,local_14->owner_id);
        strncpy(pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].owner_name,
                __src,0xc);
        pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].owner_reliability =
             1.0;
        uVar3 = GetBiddingInfo::lexical_block_0::index_cnt;
        uVar4 = getExpiringTime(this,local_14->expire_time,0);
        pOutMyBiddingItemInfoArray[uVar3].expire_time = uVar4;
        uVar3 = GetBiddingInfo::lexical_block_0::index_cnt;
        *(undefined4 *)
         &pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].item_info =
             *(undefined4 *)&local_14->item_info;
        *(undefined4 *)((int)&pOutMyBiddingItemInfoArray[uVar3].item_info.item_id + 3) =
             *(undefined4 *)((int)&(local_14->item_info).item_id + 3);
        *(undefined4 *)((int)&pOutMyBiddingItemInfoArray[uVar3].item_info.add_info + 2) =
             *(undefined4 *)((int)&(local_14->item_info).add_info + 2);
        pOutMyBiddingItemInfoArray[uVar3].item_info.extendInfo = (local_14->item_info).extendInfo;
        uVar6 = (local_14->item_info).abilityValue_;
        cVar2 = (local_14->item_info).guid_.data_[0];
        pMVar11 = pOutMyBiddingItemInfoArray + uVar3;
        (pMVar11->item_info).abilityType_ = (local_14->item_info).abilityType_;
        (pMVar11->item_info).abilityValue_ = uVar6;
        (pMVar11->item_info).guid_.data_[0] = cVar2;
        *(undefined4 *)(pOutMyBiddingItemInfoArray[uVar3].item_info.guid_.data_ + 1) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 1);
        *(undefined4 *)(pOutMyBiddingItemInfoArray[uVar3].item_info.guid_.data_ + 5) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 5);
        *(undefined4 *)(pOutMyBiddingItemInfoArray[uVar3].item_info.guid_.data_ + 9) =
             *(undefined4 *)((local_14->item_info).guid_.data_ + 9);
        *(undefined4 *)(pOutMyBiddingItemInfoArray[uVar3].item_info.random_option_.option_ + 1) =
             *(undefined4 *)((local_14->item_info).random_option_.option_ + 1);
        *(undefined4 *)
         &pOutMyBiddingItemInfoArray[uVar3].item_info.random_option_.option_[2].first_value_ =
             *(undefined4 *)&(local_14->item_info).random_option_.option_[2].first_value_;
        *(undefined4 *)
         &pOutMyBiddingItemInfoArray[uVar3].item_info.random_option_.modify_option_.first_value_ =
             *(undefined4 *)&(local_14->item_info).random_option_.modify_option_.first_value_;
        pOutMyBiddingItemInfoArray[uVar3].item_info.reserved_capacity.reserved_1[0] =
             (local_14->item_info).reserved_capacity.reserved_1[0];
        pOutMyBiddingItemInfoArray[uVar3].item_info.reserved_capacity.reserved_1[1] =
             (local_14->item_info).reserved_capacity.reserved_1[1];
        pOutMyBiddingItemInfoArray[uVar3].item_info.reserved_capacity.reserved_2 =
             (local_14->item_info).reserved_capacity.reserved_2;
        pSVar10 = Auction::GetItemInfo
                            (this->mpAuction,
                             pOutMyBiddingItemInfoArray[GetBiddingInfo::lexical_block_0::index_cnt].
                             item_info.item_id);
        uVar3 = GetBiddingInfo::lexical_block_0::index_cnt;
        local_10 = (_Base_ptr)(uint)pSVar10->category_;
        uVar4 = DnfItemInfo::getAbilityType(&local_14->item_info);
        pOutMyBiddingItemInfoArray[uVar3].item_info.abilityType_ = uVar4;
        uVar3 = GetBiddingInfo::lexical_block_0::index_cnt;
        uVar6 = DnfItemInfo::getAbilityValue(&local_14->item_info);
        pOutMyBiddingItemInfoArray[uVar3].item_info.abilityValue_ = uVar6;
        GetBiddingInfo::lexical_block_0::index_cnt = GetBiddingInfo::lexical_block_0::index_cnt + 1;
        __gnu_cxx::
        __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
        ::operator++((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                      *)(local_30 + 8));
      }
      *pInOutItemNum = GetBiddingInfo::lexical_block_0::index_cnt;
    }
    iVar7 = 0;
  }
  return iVar7;
}

// Address: 0x8054cc6
// Name: AuctionDictionary::getCharacterName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2576
// Evidence: ev_f1fc1efd3efa526c2f0f8655d2d58eafeffab90b5085f000a8bd06bbed220979
/* DWARF original prototype: char * getCharacterName(AuctionDictionary * this, int characterId) */

char * __thiscall AuctionDictionary::getCharacterName(AuctionDictionary *this,int characterId)

{
  bool bVar1;
  TraceLog *this_00;
  CharacterNameStruct *pCVar2;
  pair<const_int,_AuctionDictionary::CharacterNameStruct*> *ppVar3;
  _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_> local_10 [2];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
                       iter@[???] */
  std::
  map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
  ::find((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
          *)&local_14,(int *)&this->mCharacterNameTable);
  std::
  map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
  ::end((map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>::
          operator==(&local_14,local_10);
  if (bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"getCharacterName, failed(), characterId : %d",characterId);
    pCVar2 = (CharacterNameStruct *)&DAT_08151740;
  }
  else {
    ppVar3 = std::_Rb_tree_iterator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>
             ::operator->(&local_14);
    pCVar2 = ppVar3->second;
  }
  return pCVar2->char_name;
}

// Address: 0x8054d5e
// Name: AuctionDictionary::AuctionDictionaryData::PrintOut
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2628
// Evidence: ev_4b267fb977df6c1a4454f0d85ac00dabf35e711c6cf417d992963695c533bb12
/* DWARF original prototype: void PrintOut(AuctionDictionaryData * this, __int64 auctionId) */

void __thiscall
AuctionDictionary::AuctionDictionaryData::PrintOut(AuctionDictionaryData *this,__int64 auctionId)

{
  long lVar1;
  int iVar2;
  int iVar3;
  int iVar4;
  int iVar5;
  TraceLog *this_00;
  char local_21c [524];
  
                    /* Unresolved local var: char[512] temp@[???] */
  PrintDnfItemInfo(&this->item_info,local_21c);
  lVar1 = this->expire_time;
  iVar2 = this->buyer_id;
  iVar3 = this->owner_id;
  iVar4 = this->instant_price;
  iVar5 = this->price;
  this_00 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (this_00,5,"%llu:%d:%d:%d:%d:%d:%s",(undefined4)auctionId,auctionId._4_4_,iVar5,iVar4,
             iVar3,iVar2,lVar1,local_21c);
  return;
}

// Address: 0x8054e26
// Name: AuctionDictionary::AuctionDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2635
// Evidence: ev_fa85f68f5ee4b8d7206f9761ce7c884f377cb982ce2f016e064af1b7c66681a0
/* DWARF original prototype: void AuctionDictionary(AuctionDictionary * this) */

void __thiscall AuctionDictionary::AuctionDictionary(AuctionDictionary *this)

{
  this->_vptr_AuctionDictionary = (_func_int_varargs **)&PTR__AuctionDictionary_08151ca8;
  this->mpAuction = (Auction *)0x0;
  nsl::object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>::
  object_pool_by_boost_pool(&this->mAuctionDicDataPool,0x20);
                    /* try { // try from 08054e60 to 08054e64 has its CatchHandler @ 08054fb4 */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::map(&this->mAuctionDicTable);
                    /* try { // try from 08054e6e to 08054e72 has its CatchHandler @ 08054f9c */
  ExpireTimeDictionary::ExpireTimeDictionary(&this->mExprTimeDic);
                    /* try { // try from 08054e7e to 08054e82 has its CatchHandler @ 08054f84 */
  ExpireTimeDictionary::ExpireTimeDictionary(&this->mExprTimeDicForSystemAuction);
                    /* try { // try from 08054e8e to 08054e92 has its CatchHandler @ 08054f6a */
  AveragePriceDictionary::AveragePriceDictionary(&this->mAvrgPriceDic);
                    /* try { // try from 08054e9e to 08054ea2 has its CatchHandler @ 08054f50 */
  CharacterDictionary::CharacterDictionary(&this->mRegisterDic);
                    /* try { // try from 08054eae to 08054eb2 has its CatchHandler @ 08054f36 */
  CharacterDictionary::CharacterDictionary(&this->mBidderDic);
                    /* try { // try from 08054ec6 to 08054eca has its CatchHandler @ 08054f1c */
  nsl::object_pool_by_boost_pool<AuctionDictionary::CharacterNameStruct,_int,_int,_int>::
  object_pool_by_boost_pool(&this->mCharacterNamePool,0x20);
                    /* try { // try from 08054ed6 to 08054eda has its CatchHandler @ 08054f02 */
  std::
  map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
  ::map(&this->mCharacterNameTable);
  memset(this->mpSzBuffer,0,0x1000);
  return;
}

// Address: 0x8054fd2
// Name: AuctionDictionary::~AuctionDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2641
// Evidence: ev_752675e32deb3822641ad5dc8c047be646388e47f09946f6ada0cee42d69366a
/* WARNING: Removing unreachable block (ram,0x08055180) */
/* DWARF original prototype: void ~AuctionDictionary(AuctionDictionary * this, int __in_chrg) */

void __thiscall AuctionDictionary::~AuctionDictionary(AuctionDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_AuctionDictionary = (_func_int_varargs **)&PTR__AuctionDictionary_08151ca8;
                    /* try { // try from 08054fec to 08054ff0 has its CatchHandler @ 08054ff3 */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::clear(&this->mAuctionDicTable);
                    /* try { // try from 08055018 to 0805501c has its CatchHandler @ 0805501f */
  std::
  map<const_int,_AuctionDictionary::CharacterNameStruct*,_std::less<const_int>,_std::allocator<std::pair<const_int,_AuctionDictionary::CharacterNameStruct*>_>_>
  ::~map(&this->mCharacterNameTable,in_stack_ffffffe8);
                    /* try { // try from 08055044 to 08055048 has its CatchHandler @ 0805504b */
  nsl::object_pool_by_boost_pool<AuctionDictionary::CharacterNameStruct,_int,_int,_int>::
  ~object_pool_by_boost_pool(&this->mCharacterNamePool,in_stack_ffffffe8);
                    /* try { // try from 08055070 to 08055074 has its CatchHandler @ 08055077 */
  CharacterDictionary::~CharacterDictionary(&this->mBidderDic,in_stack_ffffffe8);
                    /* try { // try from 0805509c to 080550a0 has its CatchHandler @ 080550a3 */
  CharacterDictionary::~CharacterDictionary(&this->mRegisterDic,in_stack_ffffffe8);
                    /* try { // try from 080550c8 to 080550cc has its CatchHandler @ 080550cf */
  AveragePriceDictionary::~AveragePriceDictionary(&this->mAvrgPriceDic,in_stack_ffffffe8);
                    /* try { // try from 080550f4 to 080550f8 has its CatchHandler @ 080550fb */
  ExpireTimeDictionary::~ExpireTimeDictionary(&this->mExprTimeDicForSystemAuction,in_stack_ffffffe8)
  ;
                    /* try { // try from 0805511c to 08055120 has its CatchHandler @ 08055123 */
  ExpireTimeDictionary::~ExpireTimeDictionary(&this->mExprTimeDic,in_stack_ffffffe8);
                    /* try { // try from 08055144 to 08055148 has its CatchHandler @ 0805514b */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::~map(&this->mAuctionDicTable,in_stack_ffffffe8);
  nsl::object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>::
  ~object_pool_by_boost_pool(&this->mAuctionDicDataPool,in_stack_ffffffe8);
  return;
}

// Address: 0x8055192
// Name: AuctionDictionary::~AuctionDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2641
// Evidence: ev_3e753fbf8a00004beaf2bf8c469fca1d16cb4116589dd1fe125a9e9558df2cfc
/* DWARF original prototype: void ~AuctionDictionary(AuctionDictionary * this, int __in_chrg) */

void __thiscall AuctionDictionary::~AuctionDictionary(AuctionDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~AuctionDictionary(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80551b0
// Name: AuctionDictionary::PutDBExpireHistory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2669
// Evidence: ev_8379a94804917d28dd014418e875e73855276316ef43a04684535d61c29aa9a8
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PutDBExpireHistory(AuctionDictionary * this, __int64 auctionId,
   int buyerId, AuctionDictionaryData * pAucDicData, int price, int count,
   AUCTION_HISTORY_EVENT_TYPE event_type) */

void __thiscall
AuctionDictionary::PutDBExpireHistory
          (AuctionDictionary *this,__int64 auctionId,int buyerId,AuctionDictionaryData *pAucDicData,
          int price,int count,AUCTION_HISTORY_EVENT_TYPE event_type)

{
  Auction *this_00;
  PAY_TYPE PVar1;
  CommonDataPool *this_01;
  NSLDBThread *this_02;
  int in_GS_OFFSET;
  tagAUCTION_DB_EXPIRE_HISTORY local_94;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: DBTR_AUCTION_DB_EXPIRE_HISTORY dbtr_history@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  tagAUCTION_DB_EXPIRE_HISTORY::tagAUCTION_DB_EXPIRE_HISTORY(&local_94);
  local_94.expire_time = pAucDicData->expire_time;
  local_94.event_type = (uchar)event_type;
  local_94.owner_id = pAucDicData->owner_id;
  local_94.buyer_id = buyerId;
  local_94.price = price;
  local_94.item_info._0_4_ = *(undefined4 *)&pAucDicData->item_info;
  local_94.item_info._4_2_ = SUB42(*(undefined4 *)((int)&(pAucDicData->item_info).item_id + 3),0);
  local_94.item_info.endurance =
       (ushort)((uint)*(undefined4 *)((int)&(pAucDicData->item_info).add_info + 2) >> 0x10);
  local_94.item_info.extendInfo = (pAucDicData->item_info).extendInfo;
  local_94.item_info.abilityType_ = (pAucDicData->item_info).abilityType_;
  local_94.item_info.abilityValue_ = (pAucDicData->item_info).abilityValue_;
  local_94.item_info.guid_.data_[0] = (pAucDicData->item_info).guid_.data_[0];
  local_94.item_info.guid_.data_._1_4_ = *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 1);
  local_94.item_info.guid_.data_._5_4_ = *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 5);
  local_94.item_info._28_4_ = *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 9);
  local_94.item_info.random_option_.option_._3_4_ =
       *(undefined4 *)((pAucDicData->item_info).random_option_.option_ + 1);
  local_94.item_info.random_option_._7_4_ =
       *(undefined4 *)&(pAucDicData->item_info).random_option_.option_[2].first_value_;
  local_94.item_info._40_4_ =
       *(undefined4 *)&(pAucDicData->item_info).random_option_.modify_option_.first_value_;
  local_94.item_info.reserved_capacity.reserved_1[0] =
       (pAucDicData->item_info).reserved_capacity.reserved_1[0];
  local_94.item_info.reserved_capacity.reserved_1[1] =
       (pAucDicData->item_info).reserved_capacity.reserved_1[1];
  local_94.item_info.reserved_capacity.reserved_2 =
       (pAucDicData->item_info).reserved_capacity.reserved_2;
  local_94.unit_price = pAucDicData->unit_price;
  local_94.item_info.add_info = count;
  local_94.auction_id = auctionId;
  this_00 = G_Auction();
  PVar1 = Auction::GetPayType(this_00);
  if (PVar1 == PAY_TYPE_POINT) {
    local_94.commission = 0;
    local_94.owner_type = pAucDicData->owner_type;
  }
  local_94.owner_postal_id = 0;
  local_94.buyer_postal_id = 0;
  this_01 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_01,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_94.super_DBTR_HEADER);
  this_02 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(this_02,local_14);
  return;
}

// Address: 0x8055328
// Name: AuctionDictionary::PutDBBuyerHistory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2702
// Evidence: ev_a6e797ab73b6b72883a345a8e884175dca80fd8b81b4bd76a73c4f15d29fed1f
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PutDBBuyerHistory(AuctionDictionary * this, __int64 auctionId, int
   pre_buyer_id, int buyer_id, int pre_price, int price) */

void __thiscall
AuctionDictionary::PutDBBuyerHistory
          (AuctionDictionary *this,__int64 auctionId,int pre_buyer_id,int buyer_id,int pre_price,
          int price)

{
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  tagAUCTION_DB_BUYER_HISTORY local_45;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: DBTR_AUCTION_DB_BUYER_HISTORY dbtr_buyer@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  tagAUCTION_DB_BUYER_HISTORY::tagAUCTION_DB_BUYER_HISTORY(&local_45);
  local_45.pre_buyer_id = pre_buyer_id;
  local_45.buyer_id = buyer_id;
  local_45.pre_price = pre_price;
  local_45.price = price;
  local_45.pre_buyer_postal_id = 0;
  local_45.auction_id = auctionId;
  this_00 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_00,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_45.super_DBTR_HEADER);
  this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(this_01,local_14);
  return;
}

// Address: 0x80553ea
// Name: AuctionDictionary::PutDBUpdateItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2719
// Evidence: ev_db8236ce64c74b1ade7efbd18906a4a728678701f8529a5f5ca824f7c1d36eb9
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PutDBUpdateItem(AuctionDictionary * this, __int64 auctionId, int
   instant_price, int add_info) */

void __thiscall
AuctionDictionary::PutDBUpdateItem
          (AuctionDictionary *this,__int64 auctionId,int instant_price,int add_info)

{
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  tagAUCTION_DB_UPDATE_ITEM local_39;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: DBTR_AUCTION_DB_UPDATE_ITEM dbtr_update_item@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  tagAUCTION_DB_UPDATE_ITEM::tagAUCTION_DB_UPDATE_ITEM(&local_39);
  local_39.instant_price = instant_price;
  local_39.add_info = add_info;
  local_39.auction_id = auctionId;
  this_00 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_00,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_39.super_DBTR_HEADER);
  this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(this_01,local_14);
  return;
}

// Address: 0x8055498
// Name: AuctionDictionary::PutDBDeleteItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2733
// Evidence: ev_4e6755c9774d64dd99088e5892333cabe62829ea1cd7b8a6aed6944bfa8d2df6
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PutDBDeleteItem(AuctionDictionary * this, __int64 auctionId) */

void __thiscall AuctionDictionary::PutDBDeleteItem(AuctionDictionary *this,__int64 auctionId)

{
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  tagAUCTION_DB_DELETE_ITEM local_31;
  Message *local_14;
  CMsgCell *local_10;
  
                    /* Unresolved local var: DBTR_AUCTION_DB_DELETE_ITEM dbtr_delete_item@[???]
                       Unresolved local var: Message * pMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  tagAUCTION_DB_DELETE_ITEM::tagAUCTION_DB_DELETE_ITEM(&local_31);
  local_31.auction_id = auctionId;
  this_00 = nsl::DataPools::getCommonDataPool
                      (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
  local_14 = nsl::CommonDataPool::createMessage(this_00,3);
  local_10 = nsl::Message::getCellFromMessage(local_14);
  nsl::CMsgCell::operator<<(local_10,&local_31.super_DBTR_HEADER);
  this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
  nsl::NSLDBThread::PushTransaction(this_01,local_14);
  return;
}

// Address: 0x805553a
// Name: AuctionDictionary::PutDBSendPackageByExpire
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2747
// Evidence: ev_c7c28b4ed1ee2138855990f27192aeab1613d6bde38192296ab76c0d04b3e225
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void PutDBSendPackageByExpire(AuctionDictionary * this, __int64
   auctionId, int buyerId, AuctionDictionaryData * pAucDicData, int money, int commission, int
   send_money, int count, AUCTION_HISTORY_EVENT_TYPE package_type, bool entire) */

void __thiscall
AuctionDictionary::PutDBSendPackageByExpire
          (AuctionDictionary *this,__int64 auctionId,int buyerId,AuctionDictionaryData *pAucDicData,
          int money,int commission,int send_money,int count,AUCTION_HISTORY_EVENT_TYPE package_type,
          bool entire)

{
  bool bVar1;
  undefined4 uVar2;
  size_t sVar3;
  char *pcVar4;
  char (*pacVar5) [255];
  char *pcVar6;
  CommonDataPool *this_00;
  NSLDBThread *this_01;
  int in_GS_OFFSET;
  char (*local_39c) [255];
  tagGAME_DB_SEND_PACKAGE_BY_EXPIRE local_387;
  char local_a8 [128];
  STItemInfo *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: STItemInfo * pItemInfo@[???]
                       Unresolved local var: DBTR_GAME_DB_SEND_PACKAGE_BY_EXPIRE
                       dbtr_expire_package@[???]
                       Unresolved local var: char[128] _itemName@[???]
                       Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
  local_28 = Auction::GetItemInfo(this->mpAuction,(pAucDicData->item_info).item_id);
  if (local_28 != (STItemInfo *)0x0) {
    tagGAME_DB_SEND_PACKAGE_BY_EXPIRE::tagGAME_DB_SEND_PACKAGE_BY_EXPIRE(&local_387);
    local_387.package_type = (uchar)package_type;
    local_387.b_exist_buyer = true;
    local_387.send_to_buyer.owner_id = pAucDicData->owner_id;
    local_387.send_to_buyer.receiver = buyerId;
    local_387.send_to_buyer.money = 0;
    local_387.send_to_buyer.item_info._0_4_ = *(undefined4 *)&pAucDicData->item_info;
    uVar2 = *(undefined4 *)((int)&(pAucDicData->item_info).item_id + 3);
    local_387.send_to_buyer.item_info.item_id._3_1_ = (undefined1)uVar2;
    local_387.send_to_buyer.item_info.field_2.uniItemAttr = (uchar)((uint)uVar2 >> 8);
    local_387.send_to_buyer.item_info.add_info._0_2_ = (undefined2)((uint)uVar2 >> 0x10);
    uVar2 = *(undefined4 *)((int)&(pAucDicData->item_info).add_info + 2);
    local_387.send_to_buyer.item_info.add_info._2_2_ = (undefined2)uVar2;
    local_387.send_to_buyer.item_info.endurance = (ushort)((uint)uVar2 >> 0x10);
    local_387.send_to_buyer.item_info.extendInfo = (pAucDicData->item_info).extendInfo;
    local_387.send_to_buyer.item_info.abilityType_ = (pAucDicData->item_info).abilityType_;
    local_387.send_to_buyer.item_info.abilityValue_ = (pAucDicData->item_info).abilityValue_;
    local_387.send_to_buyer.item_info.guid_.data_[0] = (pAucDicData->item_info).guid_.data_[0];
    local_387.send_to_buyer.item_info.guid_.data_._1_4_ =
         *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 1);
    local_387.send_to_buyer.item_info.guid_.data_._5_4_ =
         *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 5);
    local_387.send_to_buyer.item_info._28_4_ =
         *(undefined4 *)((pAucDicData->item_info).guid_.data_ + 9);
    local_387.send_to_buyer.item_info.random_option_.option_._3_4_ =
         *(undefined4 *)((pAucDicData->item_info).random_option_.option_ + 1);
    local_387.send_to_buyer.item_info.random_option_._7_4_ =
         *(undefined4 *)&(pAucDicData->item_info).random_option_.option_[2].first_value_;
    local_387.send_to_buyer.item_info._40_4_ =
         *(undefined4 *)&(pAucDicData->item_info).random_option_.modify_option_.first_value_;
    local_387.send_to_buyer.item_info.reserved_capacity.reserved_1[0] =
         (pAucDicData->item_info).reserved_capacity.reserved_1[0];
    local_387.send_to_buyer.item_info.reserved_capacity.reserved_1[1] =
         (pAucDicData->item_info).reserved_capacity.reserved_1[1];
    local_387.send_to_buyer.item_info.reserved_capacity.reserved_2 =
         (pAucDicData->item_info).reserved_capacity.reserved_2;
    local_387.send_to_owner.auction_id = auctionId;
    bVar1 = Auction::IsStackableCategory(this->mpAuction,local_28->category_);
    local_387.send_to_buyer.item_info.add_info =
         CONCAT22(local_387.send_to_buyer.item_info.add_info._2_2_,
                  (undefined2)local_387.send_to_buyer.item_info.add_info);
    if (bVar1) {
      local_387.send_to_buyer.item_info.add_info = count;
    }
    uVar2 = std::string::c_str();
    snprintf(local_387.send_to_buyer.letter_text,0xff,LETTER_TEXT[2],uVar2,0x82c9ef9);
    local_387.send_to_buyer.temp_item_id =
         CONCAT13(local_387.send_to_buyer.item_info.item_id._3_1_,
                  (undefined3)local_387.send_to_buyer.item_info.item_id);
    sVar3 = strlen(local_387.send_to_buyer.letter_text);
    local_387.send_to_buyer.letter_text_length = (ushort)sVar3;
    local_387.send_to_owner.owner_id = pAucDicData->owner_id;
    local_387.send_to_owner.receiver = pAucDicData->owner_id;
    local_387.send_to_owner.money = send_money;
    local_387.send_to_owner.item_info.seal = false;
    local_387.send_to_owner.item_info.item_id = 0;
    local_387.send_to_owner.item_info.field_2.uniItemAttr = '\0';
    local_387.send_to_owner.item_info.add_info = 0;
    local_387.send_to_owner.item_info.endurance = 0;
    local_387.send_to_owner.item_info.extendInfo = 0;
    local_387.send_to_owner.item_info.abilityType_ = '\0';
    local_387.send_to_owner.item_info.abilityValue_ = 0;
    if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 != 0 ||
        *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) != 0) {
      GetRandomOptionName(&pAucDicData->item_info,local_a8,0x7f);
    }
    bVar1 = Auction::IsAvatarCategory(this->mpAuction,(uint)local_28->category_);
    if (bVar1) {
      local_39c = (char (*) [255])
                  Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
    }
    else {
      local_39c = LETTER_TEXT + 7;
    }
    if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
        *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
      pcVar4 = (char *)std::string::c_str();
    }
    else {
      pcVar4 = local_a8;
    }
    if (entire) {
      uVar2 = 10000;
    }
    else {
      uVar2 = 0;
    }
    bVar1 = Auction::IsAvatarCategory(this->mpAuction,(uint)local_28->category_);
    if (bVar1) {
      pacVar5 = (char (*) [255])
                Auction::GetAvatarColorName(this->mpAuction,(pAucDicData->item_info).add_info);
    }
    else {
      pacVar5 = LETTER_TEXT + 7;
    }
    if (*(int *)&(pAucDicData->_reg_roi_category_key).field_0 == 0 &&
        *(int *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4) == 0) {
      pcVar6 = (char *)std::string::c_str();
    }
    else {
      pcVar6 = local_a8;
    }
    snprintf(local_387.send_to_owner.letter_text,0xff,LETTER_TEXT[6],pcVar6,pacVar5,count,money,
             uVar2,commission,pcVar4,local_39c,send_money);
    sVar3 = strlen(local_387.send_to_owner.letter_text);
    local_387.send_to_owner.letter_text_length = (ushort)sVar3;
    local_387.send_to_owner.temp_item_id = (pAucDicData->item_info).item_id;
    this_00 = nsl::DataPools::getCommonDataPool
                        (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
    local_24 = nsl::CommonDataPool::createMessage(this_00,3);
    local_20 = nsl::Message::getCellFromMessage(local_24);
    nsl::CMsgCell::operator<<(local_20,&local_387.super_DBTR_HEADER);
    this_01 = nsl::Threads::getDBThread(&nsl::pApp->super_Threads,0);
    nsl::NSLDBThread::PushTransaction(this_01,local_24);
  }
  return;
}

// Address: 0x8055972
// Name: AuctionDictionary::Purchase
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2879
// Evidence: ev_1dbd411c58888c4f6c97a69002a9f888f297ce604964af06333648e05016e141
/* DWARF original prototype: int Purchase(AuctionDictionary * this, __int64 auctionId, int buyerId,
   AuctionDictionaryData * pAucDicData, int price, int count, bool entire) */

int __thiscall
AuctionDictionary::Purchase
          (AuctionDictionary *this,__int64 auctionId,int buyerId,AuctionDictionaryData *pAucDicData,
          int price,int count,bool entire)

{
  ExpireTimeDictionaryData *pEVar1;
  int price_00;
  undefined4 uVar2;
  undefined4 uVar3;
  uchar itemRefineValue;
  uchar itemUpgradeValue;
  char *pcVar4;
  TraceLog *pTVar5;
  size_t sVar6;
  ulong uVar7;
  double dVar8;
  undefined8 local_54;
  ROI_AverageKey local_4c;
  DWORD local_34;
  int local_30;
  int local_2c;
  int local_28;
  int local_24;
  int local_20;
  
                    /* Unresolved local var: int error_code@[???]
                       Unresolved local var: int commission@[???]
                       Unresolved local var: int send_money@[???]
                       Unresolved local var: ROI_AverageKey _temp_roi_average_key@[???] */
  local_34 = 0;
  local_54 = auctionId;
  PutDBExpireHistory(this,auctionId,buyerId,pAucDicData,price,count,AUCTION_HISTORY_APIECE_EVENT);
  local_30 = 0;
  if (pAucDicData->owner_type == '\x01') {
    dVar8 = Auction::GetVIPCommission(this->mpAuction);
    dVar8 = dVar8 * ((double)price / 100.0);
  }
  else {
    dVar8 = Auction::GetCommission(this->mpAuction);
    dVar8 = dVar8 * ((double)price / 100.0);
  }
  local_30 = (int)ROUND(dVar8);
  if (entire) {
    local_2c = (price - local_30) + 10000;
    local_34 = CharacterDictionary::SubAuctionId(&this->mRegisterDic,pAucDicData->owner_id,local_54)
    ;
    if (local_34 != 0) {
      return local_34;
    }
    PutDBDeleteItem(this,local_54);
    PutDBSendPackageByExpire
              (this,local_54,buyerId,pAucDicData,price,local_30,local_2c,count,
               AUCTION_HISTORY_APIECE_EVENT,true);
    local_34 = Search::Delete(&this->mpAuction->mSearch,local_54);
    uVar3 = local_54._4_4_;
    uVar2 = (undefined4)local_54;
    pcVar4 = nsl::GetErrorStr(local_34);
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar5,5,"Delete at Search module result:%s, auction_id:%llu",pcVar4,uVar2,uVar3);
    sVar6 = std::
            map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
            ::erase(&this->mAuctionDicTable,&local_54);
    uVar3 = local_54._4_4_;
    uVar2 = (undefined4)local_54;
    if (sVar6 == 0) {
      return 0xb;
    }
    uVar7 = (pAucDicData->item_info).item_id;
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar5,5,"Purchase entire, Auction ID : %llu, Item ID : %hu is deleted.",uVar2,uVar3,
               uVar7);
    pEVar1 = pAucDicData->expire_table_ptr;
    *(undefined4 *)&pEVar1->auction_id = 0;
    *(undefined4 *)((int)&pEVar1->auction_id + 4) = 0;
    nsl::object_pool_by_boost_pool<AuctionDictionary::AuctionDictionaryData,_int,_int,_int>::free
              (&this->mAuctionDicDataPool,pAucDicData);
  }
  else {
                    /* Unresolved local var: int remain_price@[???]
                       Unresolved local var: int remain_count@[???] */
    local_2c = price - local_30;
    local_28 = pAucDicData->instant_price - price;
    local_24 = (pAucDicData->item_info).add_info - count;
    if ((local_28 < 1) || (local_24 < 1)) {
      return 0x22;
    }
    pAucDicData->instant_price = local_28;
    (pAucDicData->item_info).add_info = local_24;
    PutDBUpdateItem(this,local_54,local_28,local_24);
    PutDBSendPackageByExpire
              (this,local_54,buyerId,pAucDicData,price,local_30,local_2c,count,
               AUCTION_HISTORY_APIECE_EVENT,false);
    uVar3 = local_54._4_4_;
    uVar2 = (undefined4)local_54;
    uVar7 = (pAucDicData->item_info).item_id;
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar5,5,"Purchase apiece, Auction ID : %llu, Item ID : %hu count : %d is deleted.",
               uVar2,uVar3,uVar7,count);
  }
  ROI_AverageKey::ROI_AverageKey(&local_4c);
  local_4c.baseItem_index = DnfItemInfo::GetItemId(&pAucDicData->item_info);
  local_4c.option_category.field_0._high_category_key._0_4_ =
       *(undefined4 *)&(pAucDicData->_reg_roi_category_key).field_0;
  local_4c.option_category.field_0._high_category_key._4_4_ =
       *(undefined4 *)((int)&(pAucDicData->_reg_roi_category_key).field_0 + 4);
  local_4c.option_category.field_1 = (pAucDicData->_reg_roi_category_key).field_1;
                    /* Unresolved local var: int i@[???] */
  for (local_20 = 0; local_20 < 3; local_20 = local_20 + 1) {
    *(ushort *)((int)&local_4c.field_2 + local_20 * 2) =
         (ushort)(pAucDicData->item_info).random_option_.option_[local_20].option_index_;
  }
  std::sort<short_int*>
            ((short *)&local_4c.field_2.option_index_key,(short *)((int)&local_4c.field_2 + 6));
  itemRefineValue = UpgradeSeparateInfo::GetUpgradeSeparate(&(pAucDicData->item_info).separate_info)
  ;
  price_00 = pAucDicData->unit_price;
  itemUpgradeValue = DnfItemInfo::GetUpgradeValue(&pAucDicData->item_info);
  uVar7 = DnfItemInfo::GetItemId(&pAucDicData->item_info);
  Auction::AddItemAveragePrice
            (this->mpAuction,uVar7,itemUpgradeValue,price_00,0,&local_4c,itemRefineValue,false);
  uVar3 = local_54._4_4_;
  uVar2 = (undefined4)local_54;
  uVar7 = (pAucDicData->item_info).item_id;
  pTVar5 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (pTVar5,5,"Purchase Success, Auction ID : %llu, Item ID : %hu ",uVar2,uVar3,uVar7);
  return 0;
}

// Address: 0x8055e46
// Name: AuctionDictionary::BuyItemApiece
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:3011
// Evidence: ev_7bbad7e402c6051c4f941193d5445e1f5f2d80f4f62411f030fdaba8583f330b
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: int BuyItemApiece(AuctionDictionary * this, __int64 * auctionId, int
   buyerId, int price, int count) */

int __thiscall
AuctionDictionary::BuyItemApiece
          (AuctionDictionary *this,__int64 *auctionId,int buyerId,int price,int count)

{
  bool bVar1;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar2;
  undefined1 local_28 [8];
  AuctionDictionaryData *local_20;
  _Base_ptr local_1c;
  STItemInfo *local_18;
  size_t local_14;
  undefined1 local_d;
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???]
                       Unresolved local var: AuctionDictionaryData * ptr_data@[???]
                       Unresolved local var: int total_price@[???]
                       Unresolved local var: STItemInfo * ptr_item_info@[???]
                       Unresolved local var: int error_code@[???]
                       Unresolved local var: bool entire@[???] */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)local_28,(ulonglong *)&this->mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)(local_28 + 4));
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator==((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)local_28,
                       (_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)(local_28 + 4));
  if (bVar1) {
    local_14 = 0x24;
  }
  else {
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)local_28);
    local_20 = ppVar2->second;
    if ((price < 1) || (count < 1)) {
      local_14 = 0x26;
    }
    else if (local_20->owner_id == buyerId) {
      local_14 = 0x2d;
    }
    else if (local_20->instant_price == -1) {
      local_14 = 0x26;
    }
    else {
      local_1c = (_Base_ptr)(local_20->unit_price * count);
      if (local_1c == (_Base_ptr)price) {
        if ((local_20->item_info).add_info < count) {
          local_14 = 0x2f;
        }
        else if ((local_20->buyer_id == -1) && (local_20->price == -1)) {
          local_18 = Auction::GetItemInfo(this->mpAuction,(local_20->item_info).item_id);
          if (local_18 == (STItemInfo *)0x0) {
            local_14 = 0x2b;
          }
          else {
            bVar1 = Auction::IsStackableCategory(this->mpAuction,local_18->category_);
            if (bVar1) {
              local_14 = 0;
              local_d = (local_20->item_info).add_info == count;
              local_14 = Purchase(this,*auctionId,buyerId,local_20,price,count,(bool)local_d);
              if (local_14 == 0) {
                PutDBBuyerHistory(this,*auctionId,-1,buyerId,0,price);
                local_14 = 0;
              }
            }
            else {
              local_14 = 0x2b;
            }
          }
        }
        else {
          local_14 = 0x2e;
        }
      }
      else {
        local_14 = 0x26;
      }
    }
  }
  return local_14;
}

// Address: 0x8056042
// Name: AuctionDictionary::GetAuctionDicData
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:3081
// Evidence: ev_0ae4116511b1be8905a4026d84b906493edebb7868b34b197e4f645d82348023
/* DWARF original prototype: AuctionDictionaryData * GetAuctionDicData(AuctionDictionary * this,
   __int64 auctionId) */

AuctionDictionaryData * __thiscall
AuctionDictionary::GetAuctionDicData(AuctionDictionary *this,__int64 auctionId)

{
  bool bVar1;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar2;
  AuctionDictionaryData *pAVar3;
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_14;
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???] */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)&local_14,(ulonglong *)&this->mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)local_10);
  bVar1 = std::
          _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=(&local_14,local_10);
  if (bVar1) {
    ppVar2 = std::
             _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->(&local_14);
    pAVar3 = ppVar2->second;
  }
  else {
    pAVar3 = (AuctionDictionaryData *)0x0;
  }
  return pAVar3;
}

// Address: 0x80560b8
// Name: AuctionDictionary::GetOwnerIsVIP
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:3092
// Evidence: ev_ab5f91bd1b9542d3dfb5c67f2049d496aa3e59aed874b912b7c281c2b1181c7a
/* DWARF original prototype: uchar GetOwnerIsVIP(AuctionDictionary * this, __int64 auctionid,
   OwnerInfo * info) */

uchar __thiscall
AuctionDictionary::GetOwnerIsVIP(AuctionDictionary *this,__int64 auctionid,OwnerInfo *info)

{
  bool bVar1;
  uchar uVar2;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar3;
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_1c;
  _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_18;
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_14;
  _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???] */
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)&local_18,(ulonglong *)&this->mAuctionDicTable);
  std::
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  ::_Rb_tree_const_iterator(&local_1c,&local_18);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)local_10);
  std::
  _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
  ::_Rb_tree_const_iterator(&local_14,local_10);
  bVar1 = std::
          _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=(&local_1c,&local_14);
  if (bVar1) {
    ppVar3 = std::
             _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->(&local_1c);
    info->is_vip = ppVar3->second->owner_type != '\0';
    info->average_price = 0;
    ppVar3 = std::
             _Rb_tree_const_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->(&local_1c);
    uVar2 = ppVar3->second->owner_type;
  }
  else {
    uVar2 = '\0';
  }
  return uVar2;
}

// Address: 0x805617c
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:3101
// Evidence: ev_1e15fe6aef5202fc69aca79d9b935657aede26741713497640f9d08c72580ecc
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
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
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

// Address: 0x805627b
// Name: _GLOBAL__I__Z19GetRandomOptionNameP11DnfItemInfoPci
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:3101
// Evidence: ev_4a04e779413914b986577037fc7a31a71fb94dbae0d19557a96c52673bbe9594
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__Z19GetRandomOptionNameP11DnfItemInfoPci(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

// Address: 0x8056c16
// Name: AuctionDictionary::isInvalidPrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionDictionary.cpp:2569
// Evidence: ev_5adba3202e40d51e007f9e098f6d8b4e281a0a6e7d9bd2fc5388ec7639363f99
/* DWARF original prototype: bool isInvalidPrice(AuctionDictionary * this, int price) */

bool __thiscall AuctionDictionary::isInvalidPrice(AuctionDictionary *this,int price)

{
  return (bool)((byte)~(byte)((uint)price >> 0x18) >> 7);
}

