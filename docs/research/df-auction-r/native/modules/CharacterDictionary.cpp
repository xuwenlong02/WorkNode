/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8066b50
// Name: CharacterDictionary::AddAuctionId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:9
// Evidence: ev_7b7a30a28c817dc582b99f61c38a38ccf2d919d5d0f3f3b18bb1e26d20c841c2
/* DWARF original prototype: int AddAuctionId(CharacterDictionary * this, int characterId, __int64
   auctionId) */

int __thiscall
CharacterDictionary::AddAuctionId(CharacterDictionary *this,int characterId,__int64 auctionId)

{
  bool bVar1;
  pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *ppVar2;
  CharacterDictionaryData *this_00;
  __int64 local_54;
  pair<std::_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>,_bool>
  local_48;
  undefined1 local_40 [12];
  undefined1 local_34 [16];
  pair<int,_CharacterDictionary::CharacterDictionaryData*> local_24 [2];
  
                    /* Unresolved local var: CharacterDictionaryData * ptr_data@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                       find_iter@[???] */
  local_54 = auctionId;
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::find((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
          *)local_40,(int *)&this->mCharacterDicTable);
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::end((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
         *)(local_40 + 8));
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>::
          operator!=((_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                      *)local_40,
                     (_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                      *)(local_40 + 8));
  if (bVar1) {
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                           *)local_40);
    local_40._4_4_ = ppVar2->second;
  }
  else {
                    /* Unresolved local var:
                       pair<std::_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>,_bool>
                       ch_pair@[???] */
    this_00 = operator_new(0xc);
                    /* try { // try from 08066bdb to 08066bdf has its CatchHandler @ 08066be2 */
    CharacterDictionaryData::CharacterDictionaryData(this_00);
    if (this_00 == (CharacterDictionaryData *)0x0) {
      return 9;
    }
    local_40._4_4_ = this_00;
    std::
    pair<std::_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>,_bool>
    ::pair(&local_48);
    std::make_pair<const_int&,_CharacterDictionary::CharacterDictionaryData*&>
              (local_24,&characterId,(CharacterDictionaryData **)(local_40 + 4));
    std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>::
    pair<int,_CharacterDictionary::CharacterDictionaryData*>
              ((pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *)(local_34 + 8),
               local_24);
    std::
    map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
    ::insert((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
              *)local_34,
             (pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *)
             &this->mCharacterDicTable);
    std::
    pair<std::_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>,_bool>
    ::operator=(&local_48,
                (pair<std::_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>,_bool>
                 *)local_34);
    if (local_48.second != true) {
      return 0xc;
    }
  }
  std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::push_back
            ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
             local_40._4_4_,&local_54);
  return 0;
}

// Address: 0x8066cae
// Name: CharacterDictionary::SubAuctionId
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:39
// Evidence: ev_bc571819eee0d1b829915d36f8f391bc24f824562ffcbacd869d2116df4eeb34
/* DWARF original prototype: int SubAuctionId(CharacterDictionary * this, int characterId, __int64
   auctionId) */

int __thiscall
CharacterDictionary::SubAuctionId(CharacterDictionary *this,int characterId,__int64 auctionId)

{
  bool bVar1;
  int iVar2;
  pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *ppVar3;
  ulonglong *puVar4;
  vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> local_38;
  undefined1 local_24 [20];
  __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
  local_10;
  
                    /* Unresolved local var: CharacterDictionaryData * ptr_data@[???]
                       Unresolved local var: AuctionIdListIterator id_list_iterator@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                       find_iter@[???] */
  local_38.super__Vector_base<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>.
  _M_impl._4_8_ = auctionId;
  __gnu_cxx::
  __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
  ::__normal_iterator((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                       *)(local_24 + 4));
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::find((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
          *)local_24,(int *)&this->mCharacterDicTable);
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::end((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
         *)(local_24 + 8));
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                      *)local_24,
                     (_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                      *)(local_24 + 8));
  if (bVar1) {
    iVar2 = 0x22;
  }
  else {
    ppVar3 = std::
             _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                           *)local_24);
    local_10._M_current = (ulonglong *)ppVar3->second;
    std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::begin(&local_38);
    local_24._4_4_ =
         local_38.
         super__Vector_base<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>._M_impl
         ._M_start;
    while( true ) {
      std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::end
                ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
                 (local_24 + 0xc));
      bVar1 = __gnu_cxx::
              operator!=<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                        ((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                          *)(local_24 + 4),
                         (__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                          *)(local_24 + 0xc));
      if (!bVar1) break;
      puVar4 = __gnu_cxx::
               __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
               ::operator*((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                            *)(local_24 + 4));
      if (local_38.
          super__Vector_base<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>.
          _M_impl._4_8_ == *puVar4) {
        std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::erase
                  ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
                   (local_24 + 0x10),local_10);
        break;
      }
      __gnu_cxx::
      __normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
      ::operator++((__normal_iterator<long_long_unsigned_int*,_std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>_>
                    *)(local_24 + 4));
    }
    bVar1 = std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::empty
                      ((vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_> *)
                       local_10._M_current);
    if (bVar1) {
      std::
      map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
      ::erase(&this->mCharacterDicTable,&characterId);
    }
    iVar2 = 0;
  }
  return iVar2;
}

// Address: 0x8066e00
// Name: CharacterDictionary::GetAuctionIdList
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:77
// Evidence: ev_b7ad2d53537f8d3a58311bb5c6ad94a1871c3414066a8959d0e4bc8bf1dfdd7d
/* DWARF original prototype: int GetAuctionIdList(CharacterDictionary * this, int characterId,
   CharacterDictionaryData * * rpOutCharacterDicData) */

int __thiscall
CharacterDictionary::GetAuctionIdList
          (CharacterDictionary *this,int characterId,CharacterDictionaryData **rpOutCharacterDicData
          )

{
  bool bVar1;
  pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *ppVar2;
  _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_> local_18;
  _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
  local_14 [4];
  
                    /* Unresolved local var: CharacterDictionaryData * ptr_data@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                       find_iter@[???] */
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::find((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
          *)&local_18,(int *)&this->mCharacterDicTable);
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::end((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
         *)local_14);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>::
          operator!=(&local_18,local_14);
  if (bVar1) {
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
             ::operator->(&local_18);
    *rpOutCharacterDicData = ppVar2->second;
  }
  else {
    *rpOutCharacterDicData = (CharacterDictionaryData *)0x0;
  }
  return 0;
}

// Address: 0x8066e84
// Name: CharacterDictionary::NowItemNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:100
// Evidence: ev_9459f10687a9f8a24ed08ab36f33dbbd30b0c37f096fe8d7542d6e078147f633
/* DWARF original prototype: int NowItemNum(CharacterDictionary * this, int ownerId) */

int __thiscall CharacterDictionary::NowItemNum(CharacterDictionary *this,int ownerId)

{
  bool bVar1;
  pair<const_int,_CharacterDictionary::CharacterDictionaryData*> *ppVar2;
  size_t sVar3;
  _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
  local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
                       find_iter@[???] */
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::find((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
          *)&local_14,(int *)&this->mCharacterDicTable);
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::end((map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
         *)local_10);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>::
          operator!=(&local_14,local_10);
  if (bVar1) {
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>
             ::operator->(&local_14);
    sVar3 = std::vector<long_long_unsigned_int,_std::allocator<long_long_unsigned_int>_>::size
                      (&ppVar2->second->auction_id_vector);
  }
  else {
    sVar3 = 0;
  }
  return sVar3;
}

// Address: 0x8066ef6
// Name: CharacterDictionary::CharacterDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:110
// Evidence: ev_502e33d6778691697c48fd5c924f836abc44441a27d98facacf32ca7799e5915
/* DWARF original prototype: void CharacterDictionary(CharacterDictionary * this) */

void __thiscall CharacterDictionary::CharacterDictionary(CharacterDictionary *this)

{
  this->_vptr_CharacterDictionary = (_func_int_varargs **)&PTR__CharacterDictionary_08153db0;
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::map(&this->mCharacterDicTable);
  return;
}

// Address: 0x8066f16
// Name: CharacterDictionary::~CharacterDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:114
// Evidence: ev_5b19b3b588357e83c593ea3d5136565bceab0eb42438e9e1c8cdb4d9860879da
/* WARNING: Removing unreachable block (ram,0x08066f6c) */
/* DWARF original prototype: void ~CharacterDictionary(CharacterDictionary * this, int __in_chrg) */

void __thiscall CharacterDictionary::~CharacterDictionary(CharacterDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_CharacterDictionary = (_func_int_varargs **)&PTR__CharacterDictionary_08153db0;
                    /* try { // try from 08066f30 to 08066f34 has its CatchHandler @ 08066f37 */
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::clear(&this->mCharacterDicTable);
  std::
  map<const_int,_CharacterDictionary::CharacterDictionaryData*,_std::less<const_int>,_std::allocator<std::pair<const_int,_CharacterDictionary::CharacterDictionaryData*>_>_>
  ::~map(&this->mCharacterDicTable,in_stack_ffffffe8);
  return;
}

// Address: 0x8066f7e
// Name: CharacterDictionary::~CharacterDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:114
// Evidence: ev_2bda2f89caa7afbd806f894ff7a4ccc8d1d9e3fd60f7362decd6a2f2b1537f9e
/* DWARF original prototype: void ~CharacterDictionary(CharacterDictionary * this, int __in_chrg) */

void __thiscall CharacterDictionary::~CharacterDictionary(CharacterDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~CharacterDictionary(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x8066f9c
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:117
// Evidence: ev_75bfb8f3eb82233619754b1d515f83d50b1d5bd95f8cfc1221be36a331e65c58
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x8066fdc
// Name: _GLOBAL__I__ZN19CharacterDictionary12AddAuctionIdEiy
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/CharacterDictionary.cpp:117
// Evidence: ev_77c515dbad7504c0dd57ce7d480d906e53524749ec0c3375b0303ed67fa5c043
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN19CharacterDictionary12AddAuctionIdEiy(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

