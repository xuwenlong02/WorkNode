/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806397c
// Name: ROI_Average_Constraint::isVaildRange
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:8
// Evidence: ev_e3a50473f1d080725af57bf99c6be20d73b610d69c1959597146752a404aa549
/* DWARF original prototype: bool isVaildRange(ROI_Average_Constraint * this) */

bool __thiscall ROI_Average_Constraint::isVaildRange(ROI_Average_Constraint *this)

{
  bool bVar1;
  
  if ((this->inf_max_price < 1) || (100 < this->inf_max_price)) {
    bVar1 = false;
  }
  else if ((this->inf_min_price < 1) || (10000 < this->inf_min_price)) {
    bVar1 = false;
  }
  else if ((this->inf_prob < 1) || (100 < this->inf_prob)) {
    bVar1 = false;
  }
  else if ((this->inf_limit_count < 1) || (100 < this->inf_limit_count)) {
    bVar1 = false;
  }
  else if ((this->inf_base_mul_min_a < 1) || (1000 < this->inf_base_mul_min_a)) {
    bVar1 = false;
  }
  else if ((this->inf_base_mul_max_b < 1) || (1000 < this->inf_base_mul_max_b)) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x8063a36
// Name: AveragePriceDictionary::makeItemAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:46
// Evidence: ev_d8525f934c706f7867bafd830aafedb596ccce5b0aff77c232cfbe703cfa7ba1
/* DWARF original prototype: int makeItemAveragePrice(AveragePriceDictionary * this, ulong itemId,
   uchar itemUpgradeValue, int averagePrice, uint _purchase_cnt, ROI_AverageKey * _roi_average_key,
   uchar itemRefineValue) */

int __thiscall
AveragePriceDictionary::makeItemAveragePrice
          (AveragePriceDictionary *this,ulong itemId,uchar itemUpgradeValue,int averagePrice,
          uint _purchase_cnt,ROI_AverageKey *_roi_average_key,uchar itemRefineValue)

{
  uchar uVar1;
  uchar itemRefineValue_00;
  bool bVar2;
  int iVar3;
  undefined3 in_stack_0000000d;
  undefined3 in_stack_0000001d;
  pair<std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>,_bool>
  local_70;
  AveragePriceDictionaryData *local_68;
  undefined1 local_64 [16];
  pair<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*> local_54;
  undefined1 local_4c [36];
  pair<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*> local_28;
  
  itemRefineValue_00 = itemRefineValue;
  uVar1 = itemUpgradeValue;
                    /* Unresolved local var: AveragePriceDictionaryData * ptr_data@[???] */
  bVar2 = isValidUpgradeValue(this,itemUpgradeValue);
  if (bVar2) {
    bVar2 = isValidRefineValue(this,itemRefineValue_00);
    if (bVar2) {
      local_68 = nsl::
                 object_pool_by_boost_pool<AveragePriceDictionary::AveragePriceDictionaryData,_int,_int,_int>
                 ::malloc(&this->mAvrgPriceDicDataPool);
      if (local_68 == (AveragePriceDictionaryData *)0x0) {
        iVar3 = 9;
      }
      else if (averagePrice < 0) {
        iVar3 = 0x21;
      }
      else {
        local_68->average_price = averagePrice;
        local_68->average_price_notice = averagePrice;
        local_68->added_cnt = '\x0f';
        bVar2 = ROI_Category::isEmpty(&_roi_average_key->option_category);
        if (bVar2) {
                    /* Unresolved local var:
                       pair<std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>,_bool>
                       ret_pair@[???] */
          std::
          pair<std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>,_bool>
          ::pair(&local_70);
          std::
          make_pair<const_long_unsigned_int&,_AveragePriceDictionary::AveragePriceDictionaryData*&>
                    (&local_54,&itemId,&local_68);
          std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>::
          pair<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>
                    ((pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>
                      *)(local_64 + 8),&local_54);
          std::
          map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
          ::insert((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
                    *)local_64,
                   (pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>
                    *)(this->mAvrgPriceDicTable[uVar1] + itemRefineValue_00));
          std::
          pair<std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>,_bool>
          ::operator=(&local_70,
                      (pair<std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>,_bool>
                       *)local_64);
          if (local_70.second != true) {
            return 0xd;
          }
        }
        else {
          local_68->real_purchase_cnt = _purchase_cnt;
          std::
          make_pair<const_ROI_AverageKey&,_AveragePriceDictionary::AveragePriceDictionaryData*&>
                    (&local_28,_roi_average_key,&local_68);
          std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>::
          pair<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>
                    ((pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>
                      *)(local_4c + 8),&local_28);
          std::
          map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
          ::insert((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
                    *)local_4c,
                   (pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>
                    *)(this->mAvrgPrice_ROI_DicTable[uVar1] + itemRefineValue_00));
          if (local_4c[4] != _S_black) {
            return 0xd;
          }
        }
        iVar3 = 0;
      }
    }
    else {
      iVar3 = 0x20;
    }
  }
  else {
    iVar3 = 0x20;
  }
  return iVar3;
}

// Address: 0x8063c34
// Name: AveragePriceDictionary::aver_Set_ROI_Constraint
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:117
// Evidence: ev_bd87bf61eac110cf1d0907095c5b2ba92f6258688c7c5a50bb0e864d639e3e5e
/* DWARF original prototype: bool aver_Set_ROI_Constraint(AveragePriceDictionary * this,
   ROI_Average_Constraint * _constraint) */

bool __thiscall
AveragePriceDictionary::aver_Set_ROI_Constraint
          (AveragePriceDictionary *this,ROI_Average_Constraint *_constraint)

{
  (this->mRoiAverageConstraint).inf_max_price = _constraint->inf_max_price;
  (this->mRoiAverageConstraint).inf_min_price = _constraint->inf_min_price;
  (this->mRoiAverageConstraint).inf_prob = _constraint->inf_prob;
  (this->mRoiAverageConstraint).inf_limit_count = _constraint->inf_limit_count;
  (this->mRoiAverageConstraint).inf_base_mul_min_a = _constraint->inf_base_mul_min_a;
  (this->mRoiAverageConstraint).inf_base_mul_max_b = _constraint->inf_base_mul_max_b;
  return true;
}

// Address: 0x8063c7a
// Name: AveragePriceDictionary::AddItemAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:146
// Evidence: ev_bd94db430abd3c32475e19e1763096f873ce93f3def491c11f14af62b7df205c
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */
/* DWARF original prototype: int AddItemAveragePrice(AveragePriceDictionary * this, ulong itemId,
   uchar itemUpgradeValue, int price, bool * rFristAdd, int * rAveragePrice, bool isStack,
   ROI_AverageKey * _roi_average_key, uint * _real_purchase_cnt, uchar itemRefineValue) */

int __thiscall
AveragePriceDictionary::AddItemAveragePrice
          (AveragePriceDictionary *this,ulong itemId,uchar itemUpgradeValue,int price,
          bool *rFristAdd,int *rAveragePrice,bool isStack,ROI_AverageKey *_roi_average_key,
          uint *_real_purchase_cnt,uchar itemRefineValue)

{
  longlong lVar1;
  double dVar2;
  bool bVar3;
  pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar4;
  int iVar5;
  pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar6;
  uint uVar7;
  uint uVar8;
  _Base_ptr p_Var9;
  uint uVar10;
  longdouble lVar11;
  undefined1 local_64 [8];
  undefined1 local_5c [8];
  undefined1 local_54 [8];
  _Base_ptr local_4c;
  char local_45;
  _Base_ptr local_44;
  size_t local_40;
  int local_3c;
  int local_38;
  uint local_34;
  uint local_30;
  undefined8 local_2c;
  char local_22;
  char local_21;
  int local_20;
  
                    /* Unresolved local var: AveragePriceDictionaryData * ptr_data@[???]
                       Unresolved local var: bool is_first_add@[???]
                       Unresolved local var: __int64 average_price_temp@[???] */
  local_45 = '\0';
  local_44 = (_Base_ptr)0x0;
  local_40 = 0;
  bVar3 = isValidUpgradeValue(this,itemUpgradeValue);
  if (!bVar3) {
    return 0x20;
  }
  bVar3 = isValidRefineValue(this,itemRefineValue);
  if (!bVar3) {
    return 0x20;
  }
  bVar3 = ROI_Category::isEmpty(&_roi_average_key->option_category);
  if (bVar3) {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       find_iter@[???] */
    std::
    map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
    ::find((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
            *)local_5c,(ulong *)(this->mAvrgPriceDicTable[itemUpgradeValue] + itemRefineValue));
    std::
    map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
    ::end((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
           *)(local_5c + 4));
    bVar3 = std::
            _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
            ::operator!=((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                          *)local_5c,
                         (_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                          *)(local_5c + 4));
    if (bVar3) {
      ppVar4 = std::
               _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
               ::operator->((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                             *)local_5c);
      local_4c = (_Base_ptr)ppVar4->second;
      goto LAB_08063f20;
    }
                    /* Unresolved local var: int error_code@[???] */
    local_45 = '\x01';
    iVar5 = makeItemAveragePrice
                      (this,itemId,itemUpgradeValue,price,1,_roi_average_key,itemRefineValue);
    local_3c = iVar5;
  }
  else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       find_iter@[???] */
    std::
    map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
    ::find((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
            *)(local_64 + 4),
           (ROI_AverageKey *)(this->mAvrgPrice_ROI_DicTable[itemUpgradeValue] + itemRefineValue));
    std::
    map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
    ::end((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
           *)local_54);
    bVar3 = std::
            _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
            ::operator!=((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                          *)(local_64 + 4),
                         (_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                          *)local_54);
    if (bVar3) {
      ppVar6 = std::
               _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
               ::operator->((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                             *)(local_64 + 4));
      local_4c = (_Base_ptr)ppVar6->second;
      local_4c->_M_right = (_Base_ptr)((int)&local_4c->_M_right->_M_color + 1);
      *_real_purchase_cnt = (uint)local_4c->_M_right;
      goto LAB_08063f20;
    }
                    /* Unresolved local var: int error_code@[???] */
    local_45 = '\x01';
    iVar5 = makeItemAveragePrice
                      (this,itemId,itemUpgradeValue,price,*_real_purchase_cnt,_roi_average_key,
                       itemRefineValue);
    local_38 = iVar5;
  }
  if (iVar5 != 0) {
    return iVar5;
  }
LAB_08063f20:
  if (local_45 == '\0') {
                    /* Unresolved local var: __int64 average_max_limit@[???]
                       Unresolved local var: __int64 average_min_limit@[???]
                       Unresolved local var: bool submit@[???]
                       Unresolved local var: bool roi_unseal_average_submit@[???] */
    local_34 = 0;
    local_30 = 0;
    local_2c = 0;
    local_22 = 0;
    local_21 = '\x01';
    if (isStack) {
      lVar1 = ZEXT48(local_4c->_M_parent) * 3;
      local_34 = (uint)lVar1;
      local_30 = ((int)local_4c->_M_parent >> 0x1f) * 3 + (int)((ulonglong)lVar1 >> 0x20);
      dVar2 = (double)(int)local_4c->_M_parent * 0.3333333333333333;
      if (9.223372036854776e+18 <= dVar2) {
        local_2c = (longlong)ROUND(dVar2 - 9.223372036854776e+18) ^ 0x8000000000000000;
      }
      else {
        local_2c = (ulonglong)ROUND(dVar2);
      }
      iVar5 = rand();
      local_22 = iVar5 % 10 == 0;
    }
    else {
      bVar3 = ROI_Category::isEmpty(&_roi_average_key->option_category);
      if (bVar3) {
        lVar1 = ZEXT48(local_4c->_M_parent) * 3;
        local_34 = (uint)lVar1;
        local_30 = ((int)local_4c->_M_parent >> 0x1f) * 3 + (int)((ulonglong)lVar1 >> 0x20);
        dVar2 = (double)(int)local_4c->_M_parent * 0.2;
        if (9.223372036854776e+18 <= dVar2) {
          local_2c = (longlong)ROUND(dVar2 - 9.223372036854776e+18) ^ 0x8000000000000000;
        }
        else {
          local_2c = (ulonglong)ROUND(dVar2);
        }
        iVar5 = rand();
        local_22 = iVar5 == (iVar5 / 5) * 5;
      }
      else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       base_find_iter@[???] */
        p_Var9 = local_4c->_M_parent;
        uVar10 = (this->mRoiAverageConstraint).inf_max_price;
        local_34 = (uint)((ulonglong)uVar10 * ZEXT48(p_Var9));
        local_30 = ((int)p_Var9 >> 0x1f) * uVar10 + ((int)uVar10 >> 0x1f) * (int)p_Var9 +
                   (int)((ulonglong)uVar10 * ZEXT48(p_Var9) >> 0x20);
        lVar11 = (longdouble)(longlong)(int)local_4c->_M_parent;
        if ((int)local_4c->_M_parent >> 0x1f < 0) {
          lVar11 = _DAT_08153940 + lVar11;
        }
        dVar2 = ((double)(this->mRoiAverageConstraint).inf_min_price / 10000.0) * (double)lVar11;
        if (9.223372036854776e+18 <= dVar2) {
          local_2c = (longlong)ROUND(dVar2 - 9.223372036854776e+18) ^ 0x8000000000000000;
        }
        else {
          local_2c = (ulonglong)ROUND(dVar2);
        }
        iVar5 = rand();
        local_22 = iVar5 % 100 + 1 <= (this->mRoiAverageConstraint).inf_prob;
        if ((AddItemAveragePrice(unsigned_long,unsigned_char,int,bool&,int&,bool,ROI_AverageKey_const&,unsigned_int&,unsigned_char)
             ::_static_UnsealRandomOptionItem == '\0') &&
           (iVar5 = __cxa_guard_acquire(&AddItemAveragePrice(unsigned_long,unsigned_char,int,bool&,int&,bool,ROI_AverageKey_const&,unsigned_int&,unsigned_char)
                                         ::_static_UnsealRandomOptionItem), iVar5 != 0)) {
          ROI_AverageKey::ROI_AverageKey
                    (&AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
                      _static_UnsealRandomOptionItem);
          __cxa_guard_release(&AddItemAveragePrice(unsigned_long,unsigned_char,int,bool&,int&,bool,ROI_AverageKey_const&,unsigned_int&,unsigned_char)
                               ::_static_UnsealRandomOptionItem);
        }
        if (AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::_isInit !=
            true) {
                    /* Unresolved local var: int i@[???] */
          for (local_20 = 0; local_20 < 3; local_20 = local_20 + 1) {
            *(undefined2 *)
             ((int)&AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
                    _static_UnsealRandomOptionItem.option_category.field_0 + local_20 * 2) = 30000;
            *(undefined1 *)
             ((int)&AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
                    _static_UnsealRandomOptionItem.option_category.field_1 + local_20) = 0;
          }
          AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
          _static_UnsealRandomOptionItem.field_2.option_index_key._0_4_ = 0;
          AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
          _static_UnsealRandomOptionItem.field_2.option_index_key._4_4_ = 0;
          AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::_isInit =
               true;
        }
        AddItemAveragePrice::lexical_block_0::lexical_block_0_2::lexical_block_0_2_0::
        _static_UnsealRandomOptionItem.baseItem_index = itemId;
        std::
        map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
        ::find((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
                *)local_64,
               (ROI_AverageKey *)(this->mAvrgPrice_ROI_DicTable[itemUpgradeValue] + itemRefineValue)
              );
        std::
        map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
        ::end((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
               *)(local_54 + 4));
        bVar3 = std::
                _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)local_64,
                             (_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)(local_54 + 4));
        if (((bVar3) &&
            (ppVar6 = std::
                      _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                      ::operator->((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                                    *)local_64), ppVar6->second != (AveragePriceDictionaryData *)0x0
            )) && (ppVar6 = std::
                            _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                            ::operator->((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                                          *)local_64),
                  (double)price <
                  ((double)(this->mRoiAverageConstraint).inf_base_mul_min_a / 100.0) *
                  (double)ppVar6->second->average_price_notice)) {
          local_21 = '\0';
        }
      }
    }
    uVar10 = price >> 0x1f;
    if ((((uVar10 <= local_30) && ((uVar10 < local_30 || ((uint)price < local_34)))) &&
        (local_2c._4_4_ <= uVar10)) &&
       (((local_2c._4_4_ < uVar10 || ((uint)local_2c < (uint)price)) &&
        ((local_22 != '\0' && (local_21 != '\0')))))) {
      uVar7 = (uint)(byte)(char)local_4c->_M_color;
      lVar1 = ZEXT48(local_4c->_M_parent) * (ulonglong)uVar7;
      uVar8 = (uint)lVar1;
      local_44 = (_Base_ptr)(uVar8 + price);
      local_40 = ((int)local_4c->_M_parent >> 0x1f) * uVar7 + (int)((ulonglong)lVar1 >> 0x20) +
                 uVar10 + (uint)CARRY4(uVar8,price);
      *(undefined1 *)&local_4c->_M_color = (char)local_4c->_M_color + _S_black;
      p_Var9 = (_Base_ptr)__udivdi3(local_44,local_40,(char)local_4c->_M_color,0);
      if (0xf < (byte)(char)local_4c->_M_color) {
        *(undefined1 *)&local_4c->_M_color = 0xf;
      }
      local_4c->_M_parent = p_Var9;
    }
    *rAveragePrice = (int)local_4c->_M_parent;
  }
  else {
    *rFristAdd = true;
    *rAveragePrice = price;
  }
                    /* WARNING: Read-only address (ram,0x08153940) is written */
  return 0;
}

// Address: 0x80645d0
// Name: AveragePriceDictionary::GetItemAveragePrice
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:396
// Evidence: ev_bf7b5d30ad3c2aaafb38c572865f6ef0f83018a2566d84883b0d5a4d35d4c799
/* DWARF original prototype: int GetItemAveragePrice(AveragePriceDictionary * this, ulong itemId,
   uchar itemUpgradeValue, ROI_AverageKey * roi_average_key, uchar itemRefineValue, int *
   pOutAveragePrice) */

int __thiscall
AveragePriceDictionary::GetItemAveragePrice
          (AveragePriceDictionary *this,ulong itemId,uchar itemUpgradeValue,
          ROI_AverageKey *roi_average_key,uchar itemRefineValue,int *pOutAveragePrice)

{
  bool bVar1;
  int iVar2;
  pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar3;
  pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar4;
  undefined1 local_20 [8];
  _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
  local_18;
  _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
  local_14 [4];
  
                    /* Unresolved local var: AveragePriceDictionaryData * ptr_data@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       find_iter@[???] */
  bVar1 = isValidUpgradeValue(this,itemUpgradeValue);
  if (bVar1) {
    bVar1 = ROI_Category::isEmpty(&roi_average_key->option_category);
    if (bVar1) {
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::find((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
              *)(local_20 + 4),
             (ulong *)(this->mAvrgPriceDicTable[itemUpgradeValue] + itemRefineValue));
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::end((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
             *)local_14);
      bVar1 = std::
              _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
              ::operator==((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                            *)(local_20 + 4),local_14);
      if (bVar1) {
        *pOutAveragePrice = -1;
      }
      else {
        ppVar4 = std::
                 _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                               *)(local_20 + 4));
        *pOutAveragePrice = ppVar4->second->average_price_notice;
      }
      iVar2 = 0;
    }
    else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       find_iter@[???] */
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::find((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
              *)local_20,
             (ROI_AverageKey *)(this->mAvrgPrice_ROI_DicTable[itemUpgradeValue] + itemRefineValue));
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::end((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
             *)&local_18);
      bVar1 = std::
              _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
              ::operator!=((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                            *)local_20,&local_18);
      if (bVar1) {
        ppVar3 = std::
                 _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                               *)local_20);
        *pOutAveragePrice = ppVar3->second->average_price_notice;
      }
      else {
        *pOutAveragePrice = -1;
      }
      iVar2 = 0;
    }
  }
  else {
    iVar2 = 0x20;
  }
  return iVar2;
}

// Address: 0x80647ae
// Name: AveragePriceDictionary::AveragePriceDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:482
// Evidence: ev_2e395c1dad269ea184c5d5eb7427669f97831413b749ca55244995210fadde5a
/* DWARF original prototype: void AveragePriceDictionary(AveragePriceDictionary * this) */

void __thiscall AveragePriceDictionary::AveragePriceDictionary(AveragePriceDictionary *this)

{
  map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
  *this_00;
  map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
  *this_01;
  map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
  *pmVar1;
  map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
  *pmVar2;
  int iVar3;
  int local_38;
  int local_2c;
  
  this->_vptr_AveragePriceDictionary = (_func_int_varargs **)&PTR__AveragePriceDictionary_08153978;
  nsl::object_pool_by_boost_pool<AveragePriceDictionary::AveragePriceDictionaryData,_int,_int,_int>
  ::object_pool_by_boost_pool(&this->mAvrgPriceDicDataPool,0x20);
  pmVar1 = this->mAvrgPriceDicTable[0];
  for (local_38 = 0x1f; local_38 != -1; local_38 = local_38 + -1) {
    this_00 = pmVar1;
    for (iVar3 = 7; iVar3 != -1; iVar3 = iVar3 + -1) {
                    /* try { // try from 080647fb to 080647ff has its CatchHandler @ 08064812 */
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::map(this_00);
      this_00 = this_00 + 1;
    }
    pmVar1 = pmVar1 + 8;
  }
  ROI_Average_Constraint::ROI_Average_Constraint(&this->mRoiAverageConstraint);
  pmVar2 = this->mAvrgPrice_ROI_DicTable[0];
  for (local_2c = 0x1f; local_2c != -1; local_2c = local_2c + -1) {
    this_01 = pmVar2;
    for (iVar3 = 7; iVar3 != -1; iVar3 = iVar3 + -1) {
                    /* try { // try from 080648df to 080648e3 has its CatchHandler @ 080648f6 */
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::map(this_01);
      this_01 = this_01 + 1;
    }
    pmVar2 = pmVar2 + 8;
  }
  return;
}

// Address: 0x80649e4
// Name: AveragePriceDictionary::~AveragePriceDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:486
// Evidence: ev_4b3c03e19c8d3734a0f3038713828fa15a51e89282cc5ec410fb1efc6fbb898f
/* WARNING: Removing unreachable block (ram,0x08064b9e) */
/* DWARF original prototype: void ~AveragePriceDictionary(AveragePriceDictionary * this, int
   __in_chrg) */

void __thiscall
AveragePriceDictionary::~AveragePriceDictionary(AveragePriceDictionary *this,int __in_chrg)

{
  AveragePriceDictionary *this_00;
  ROI_Average_Constraint *this_01;
  int in_stack_ffffffc8;
  uint local_24;
  uint local_20;
  
  this->_vptr_AveragePriceDictionary = (_func_int_varargs **)&PTR__AveragePriceDictionary_08153978;
                    /* Unresolved local var: size_t j@[???] */
  for (local_24 = 0; local_24 < 8; local_24 = local_24 + 1) {
                    /* Unresolved local var: size_t i@[???] */
    for (local_20 = 0; local_20 < 0x20; local_20 = local_20 + 1) {
                    /* try { // try from 08064a38 to 08064a70 has its CatchHandler @ 08064a95 */
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::clear(this->mAvrgPriceDicTable[local_20] + local_24);
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::clear(this->mAvrgPrice_ROI_DicTable[local_20] + local_24);
    }
  }
  if (this != (AveragePriceDictionary *)0xffffe7c4) {
    this_00 = this + 1;
    while (this_00 != (AveragePriceDictionary *)this->mAvrgPrice_ROI_DicTable) {
      this_00 = (AveragePriceDictionary *)(this_00[-1].mAvrgPrice_ROI_DicTable[0x1f] + 7);
                    /* try { // try from 08064afe to 08064b02 has its CatchHandler @ 08064b05 */
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::~map((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
              *)this_00,in_stack_ffffffc8);
    }
  }
  if (this != (AveragePriceDictionary *)0xffffffdc) {
    this_01 = &this->mRoiAverageConstraint;
    while (this_01 != (ROI_Average_Constraint *)this->mAvrgPriceDicTable) {
      this_01 = this_01 + -1;
                    /* try { // try from 08064b62 to 08064b66 has its CatchHandler @ 08064b69 */
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::~map((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
              *)this_01,in_stack_ffffffc8);
    }
  }
  nsl::object_pool_by_boost_pool<AveragePriceDictionary::AveragePriceDictionaryData,_int,_int,_int>
  ::~object_pool_by_boost_pool(&this->mAvrgPriceDicDataPool,in_stack_ffffffc8);
  return;
}

// Address: 0x8064bb2
// Name: AveragePriceDictionary::~AveragePriceDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:486
// Evidence: ev_329756ccd7a9b08f8fe1a917c982c0704c0f22189f9a3f52a63fe338a21354c6
/* DWARF original prototype: void ~AveragePriceDictionary(AveragePriceDictionary * this, int
   __in_chrg) */

void __thiscall
AveragePriceDictionary::~AveragePriceDictionary(AveragePriceDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~AveragePriceDictionary(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x8064bd0
// Name: AveragePriceDictionary::UpdateAveragePirce
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:514
// Evidence: ev_3e24c78d74efe72938b393174c164572ad73233a405b8fd6dc10de8064af421b
/* DWARF original prototype: void UpdateAveragePirce(AveragePriceDictionary * this) */

void __thiscall AveragePriceDictionary::UpdateAveragePirce(AveragePriceDictionary *this)

{
  _Base_ptr p_Var1;
  ulong uVar2;
  longlong lVar3;
  double dVar4;
  _Rb_tree_color _Var5;
  bool bVar6;
  pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar7;
  TraceLog *this_00;
  pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*> *ppVar8;
  _Base_ptr p_Var9;
  uint uVar10;
  undefined1 local_50 [8];
  undefined1 local_48 [8];
  _Base_ptr local_40;
  _Base_ptr local_3c;
  _Base_ptr local_38;
  undefined8 local_34;
  int local_2c;
  int local_28;
  int local_24;
  int local_20;
  
                    /* Unresolved local var: AveragePriceDictionaryData * ptr_data@[???]
                       Unresolved local var: __int64 average_max_limit@[???]
                       Unresolved local var: __int64 average_min_limit@[???]
                       Unresolved local var: int j@[???] */
  for (local_2c = 0; local_2c < 8; local_2c = local_2c + 1) {
                    /* Unresolved local var: int i@[???] */
    for (local_28 = 0; local_28 < 0x20; local_28 = local_28 + 1) {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       iter_pos@[???] */
      std::
      map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::begin((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
               *)(local_50 + 4));
      while( true ) {
        std::
        map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
        ::end((map<long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
               *)local_48);
        bVar6 = std::
                _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)(local_50 + 4),
                             (_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)local_48);
        if (!bVar6) break;
        ppVar7 = std::
                 _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                               *)(local_50 + 4));
        local_40 = (_Base_ptr)ppVar7->second;
        lVar3 = ZEXT48(local_40->_M_left) * 3;
        local_3c = (_Base_ptr)lVar3;
        local_38 = (_Base_ptr)
                   (((int)local_40->_M_left >> 0x1f) * 3 + (int)((ulonglong)lVar3 >> 0x20));
        dVar4 = (double)(int)local_40->_M_left * 0.01;
        if (9.223372036854776e+18 <= dVar4) {
          local_34 = (longlong)ROUND(dVar4 - 9.223372036854776e+18) ^ 0x8000000000000000;
        }
        else {
          local_34 = (ulonglong)ROUND(dVar4);
        }
        p_Var9 = (_Base_ptr)((int)local_40->_M_parent >> 0x1f);
        if ((p_Var9 <= local_38) && ((p_Var9 < local_38 || (local_40->_M_parent < local_3c)))) {
          uVar10 = (int)local_40->_M_parent >> 0x1f;
          if ((local_34._4_4_ <= uVar10) &&
             ((local_34._4_4_ < uVar10 || ((_Base_ptr)local_34 < local_40->_M_parent)))) {
            p_Var9 = local_40->_M_parent;
            p_Var1 = local_40->_M_left;
            _Var5 = local_40->_M_color;
            ppVar7 = std::
                     _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                     ::operator->((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                                   *)(local_50 + 4));
            uVar2 = ppVar7->first;
            this_00 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog
                      (this_00,5,"item_id:%u, count:%u, befor_average:%u, after_average:%u",uVar2,
                       (uint)(byte)(char)_Var5,p_Var1,p_Var9);
            local_40->_M_left = local_40->_M_parent;
          }
        }
        std::
        _Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
        ::operator++((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                      *)(local_50 + 4));
      }
    }
  }
                    /* Unresolved local var: int j@[???] */
  for (local_24 = 0; local_24 < 8; local_24 = local_24 + 1) {
                    /* Unresolved local var: int i@[???] */
    for (local_20 = 0; local_20 < 0x20; local_20 = local_20 + 1) {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                       iter_pos@[???] */
      std::
      map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
      ::begin((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
               *)local_50);
      while( true ) {
        std::
        map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
        ::end((map<ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*,_std::less<ROI_AverageKey>,_std::allocator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>_>
               *)(local_48 + 4));
        bVar6 = std::
                _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)local_50,
                             (_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                              *)(local_48 + 4));
        if (!bVar6) break;
        ppVar8 = std::
                 _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                 ::operator->((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                               *)local_50);
        local_40 = (_Base_ptr)ppVar8->second;
        lVar3 = ZEXT48(local_40->_M_left) * 3;
        local_3c = (_Base_ptr)lVar3;
        local_38 = (_Base_ptr)
                   (((int)local_40->_M_left >> 0x1f) * 3 + (int)((ulonglong)lVar3 >> 0x20));
        dVar4 = (double)(int)local_40->_M_left * 0.01;
        if (9.223372036854776e+18 <= dVar4) {
          local_34 = (longlong)ROUND(dVar4 - 9.223372036854776e+18) ^ 0x8000000000000000;
        }
        else {
          local_34 = (ulonglong)ROUND(dVar4);
        }
        p_Var9 = (_Base_ptr)((int)local_40->_M_parent >> 0x1f);
        if ((p_Var9 <= local_38) && ((p_Var9 < local_38 || (local_40->_M_parent < local_3c)))) {
          uVar10 = (int)local_40->_M_parent >> 0x1f;
          if ((local_34._4_4_ <= uVar10) &&
             ((local_34._4_4_ < uVar10 || ((_Base_ptr)local_34 < local_40->_M_parent)))) {
            local_40->_M_left = local_40->_M_parent;
          }
        }
        std::
        _Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
        ::operator++((_Rb_tree_iterator<std::pair<const_ROI_AverageKey,_AveragePriceDictionary::AveragePriceDictionaryData*>_>
                      *)local_50);
      }
    }
  }
  return;
}

// Address: 0x8065016
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:586
// Evidence: ev_e24db20a7d80a4d92dbf058bb7096892f5f09ecefadcd275883cdf755fc8e610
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
  }
  return;
}

// Address: 0x8065093
// Name: _GLOBAL__I__ZNK22ROI_Average_Constraint12isVaildRangeEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:586
// Evidence: ev_edeec967cc1d75ae83a6ee5b8d6daa52f075b3b3e9b5eec55ddc608335c6252b
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZNK22ROI_Average_Constraint12isVaildRangeEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

// Address: 0x8065210
// Name: AveragePriceDictionary::isValidUpgradeValue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:449
// Evidence: ev_6e013876886af8b71244c77800f128ab4c17bf13b62c6e830f8d891344cd588b
/* DWARF original prototype: bool isValidUpgradeValue(AveragePriceDictionary * this, uchar
   itemUpgradeValue) */

bool __thiscall
AveragePriceDictionary::isValidUpgradeValue(AveragePriceDictionary *this,uchar itemUpgradeValue)

{
  return itemUpgradeValue < 0x20;
}

// Address: 0x8065230
// Name: AveragePriceDictionary::isValidRefineValue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AveragePriceDictionary.cpp:457
// Evidence: ev_34dfbcc966e814e77970ec436112f0337de36eeeb9e5eceb1ef9ed143e3a23fd
/* DWARF original prototype: bool isValidRefineValue(AveragePriceDictionary * this, uchar
   itemRefineValue) */

bool __thiscall
AveragePriceDictionary::isValidRefineValue(AveragePriceDictionary *this,uchar itemRefineValue)

{
  return itemRefineValue < 8;
}

