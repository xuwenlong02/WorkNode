/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806bf00
// Name: ExpireTimeDictionary::PushRegistedItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:9
// Evidence: ev_f4ce3b86ad7554e2b9fcdba8b2eba3c70ea78b064a6815f0f19a06b85d27d94d
/* DWARF original prototype: int PushRegistedItem(ExpireTimeDictionary * this, long expireTime,
   __int64 auctionId, ExpireTimeDictionaryData * * pOutEtData) */

int __thiscall
ExpireTimeDictionary::PushRegistedItem
          (ExpireTimeDictionary *this,long expireTime,__int64 auctionId,
          ExpireTimeDictionaryData **pOutEtData)

{
  int iVar1;
  ExpireTimeDictionaryData *local_10 [3];
  
                    /* Unresolved local var: ExpireTimeDictionaryData * ptr_data@[???] */
  local_10[0] = nsl::
                object_pool_by_boost_pool<ExpireTimeDictionary::ExpireTimeDictionaryData,_int,_int,_int>
                ::malloc(&this->mExpireTimeDicDataPool);
  if (local_10[0] == (ExpireTimeDictionaryData *)0x0) {
    iVar1 = 9;
  }
  else {
    local_10[0]->expire_time = expireTime;
    local_10[0]->auction_id = auctionId;
    std::
    queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
    ::push(&this->mExpireTimeDicQueue,local_10);
    *pOutEtData = local_10[0];
    iVar1 = 0;
  }
  return iVar1;
}

// Address: 0x806bf6c
// Name: ExpireTimeDictionary::PeekMostRecentExpireItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:29
// Evidence: ev_0af48fd7a6fc7fc7b08fcca2165ff61692c9dc2ec48c935ed4e66520f5347656
/* DWARF original prototype: int PeekMostRecentExpireItem(ExpireTimeDictionary * this,
   ExpireTimeDictionaryData * * pOutEtData) */

int __thiscall
ExpireTimeDictionary::PeekMostRecentExpireItem
          (ExpireTimeDictionary *this,ExpireTimeDictionaryData **pOutEtData)

{
  bool bVar1;
  int iVar2;
  ExpireTimeDictionaryData **ppEVar3;
  
  bVar1 = std::
          queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
          ::empty(&this->mExpireTimeDicQueue);
  if (bVar1) {
    iVar2 = 0x2c;
  }
  else {
    ppEVar3 = std::
              queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
              ::front(&this->mExpireTimeDicQueue);
    *pOutEtData = *ppEVar3;
    iVar2 = 0;
  }
  return iVar2;
}

// Address: 0x806bfa8
// Name: ExpireTimeDictionary::PopMostRecentExpireItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:46
// Evidence: ev_a8d924eef8285279ae0e3c70f5a42e8d26c202df345bde62d6c31b09a5bbe105
/* DWARF original prototype: int PopMostRecentExpireItem(ExpireTimeDictionary * this) */

int __thiscall ExpireTimeDictionary::PopMostRecentExpireItem(ExpireTimeDictionary *this)

{
  ExpireTimeDictionaryData *p;
  bool bVar1;
  int iVar2;
  ExpireTimeDictionaryData **ppEVar3;
  
                    /* Unresolved local var: ExpireTimeDictionaryData * ptr_data@[???] */
  bVar1 = std::
          queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
          ::empty(&this->mExpireTimeDicQueue);
  if (bVar1) {
    iVar2 = 0x2c;
  }
  else {
    ppEVar3 = std::
              queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
              ::front(&this->mExpireTimeDicQueue);
    p = *ppEVar3;
    std::
    queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
    ::pop(&this->mExpireTimeDicQueue);
    nsl::object_pool_by_boost_pool<ExpireTimeDictionary::ExpireTimeDictionaryData,_int,_int,_int>::
    free(&this->mExpireTimeDicDataPool,p);
    iVar2 = 0;
  }
  return iVar2;
}

// Address: 0x806c004
// Name: ExpireTimeDictionary::ExpireTimeDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:63
// Evidence: ev_0fc6a7618a8ae2d6330e0b3e9bcd1020f2a3931496aa8ce0be9c50a8df6b46c9
/* DWARF original prototype: void ExpireTimeDictionary(ExpireTimeDictionary * this) */

void __thiscall ExpireTimeDictionary::ExpireTimeDictionary(ExpireTimeDictionary *this)

{
  deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>
  *__c;
  deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>
  local_34;
  
  this->_vptr_ExpireTimeDictionary = (_func_int_varargs **)&PTR__ExpireTimeDictionary_08155350;
  nsl::object_pool_by_boost_pool<ExpireTimeDictionary::ExpireTimeDictionaryData,_int,_int,_int>::
  object_pool_by_boost_pool(&this->mExpireTimeDicDataPool,0x20);
                    /* try { // try from 0806c031 to 0806c035 has its CatchHandler @ 0806c06f */
  std::
  deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>
  ::deque(&local_34);
  __c = &local_34;
                    /* try { // try from 0806c046 to 0806c04a has its CatchHandler @ 0806c04d */
  std::
  queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
  ::queue(&this->mExpireTimeDicQueue,__c);
                    /* try { // try from 0806c068 to 0806c06c has its CatchHandler @ 0806c06f */
  std::
  deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>
  ::~deque(&local_34,(int)__c);
  return;
}

// Address: 0x806c094
// Name: ExpireTimeDictionary::~ExpireTimeDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:67
// Evidence: ev_658d250b1389e281aca0b152a4547f477a6c2623e86b2e0c48f91abc5afc330a
/* WARNING: Removing unreachable block (ram,0x0806c0ea) */
/* DWARF original prototype: void ~ExpireTimeDictionary(ExpireTimeDictionary * this, int __in_chrg)
    */

void __thiscall
ExpireTimeDictionary::~ExpireTimeDictionary(ExpireTimeDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_ExpireTimeDictionary = (_func_int_varargs **)&PTR__ExpireTimeDictionary_08155350;
                    /* try { // try from 0806c0ae to 0806c0b2 has its CatchHandler @ 0806c0b5 */
  std::
  queue<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::deque<ExpireTimeDictionary::ExpireTimeDictionaryData*,_std::allocator<ExpireTimeDictionary::ExpireTimeDictionaryData*>_>_>
  ::~queue(&this->mExpireTimeDicQueue,in_stack_ffffffe8);
  nsl::object_pool_by_boost_pool<ExpireTimeDictionary::ExpireTimeDictionaryData,_int,_int,_int>::
  ~object_pool_by_boost_pool(&this->mExpireTimeDicDataPool,in_stack_ffffffe8);
  return;
}

// Address: 0x806c0fc
// Name: ExpireTimeDictionary::~ExpireTimeDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:67
// Evidence: ev_6458b28f12a8c3776d0b49756684a97e7b9542a6770aca0a2a103aea6fd27ea2
/* DWARF original prototype: void ~ExpireTimeDictionary(ExpireTimeDictionary * this, int __in_chrg)
    */

void __thiscall
ExpireTimeDictionary::~ExpireTimeDictionary(ExpireTimeDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~ExpireTimeDictionary(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x806c11a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:69
// Evidence: ev_f9129744b104af73493b4dc8398874d8525a65b908c9cdea3280b84790c7730b
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x806c15a
// Name: _GLOBAL__I__ZN20ExpireTimeDictionary16PushRegistedItemElyPPNS_24ExpireTimeDictionaryDataE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ExpireTimeDictionary.cpp:69
// Evidence: ev_ce3b270098921a5d9943727c9421b40728da68843ae7213edae4ddee67a7c9db
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN20ExpireTimeDictionary16PushRegistedItemElyPPNS_24ExpireTimeDictionaryDataE(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

