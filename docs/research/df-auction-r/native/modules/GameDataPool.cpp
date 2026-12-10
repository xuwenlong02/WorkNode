/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806d3f4
// Name: GameDataPool::GameDataPool
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:9
// Evidence: ev_8747d1a643ca282a80ce7e274e9e5a58a4e4d923c84b2559e2203f0224e28520
/* DWARF original prototype: void GameDataPool(GameDataPool * this) */

void __thiscall GameDataPool::GameDataPool(GameDataPool *this)

{
  object_pool_by_boost_pool<auction::Character,_int,_int,_int> *this_00;
  object_pool_by_boost_pool<nsl::ConInterface,_int,_int,_int> *this_01;
  object_pool_by_boost_pool<nsl::TE_Entity<HandlerFor_TE_>,_int,_int,_int> *this_02;
  object_pool_by_boost_pool<nsl::InternalMsg,_int,_int,_int> *this_03;
  
  nsl::CommonDataPool::CommonDataPool(&this->super_CommonDataPool);
  (this->super_CommonDataPool)._vptr_CommonDataPool =
       (_func_int_varargs **)&PTR__GameDataPool_08155770;
                    /* try { // try from 0806d41a to 0806d41e has its CatchHandler @ 0806d57d */
  nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->CharacPoolLock);
                    /* try { // try from 0806d426 to 0806d42a has its CatchHandler @ 0806d565 */
  this_00 = operator_new(0x20);
                    /* try { // try from 0806d43a to 0806d43e has its CatchHandler @ 0806d441 */
  nsl::object_pool_by_boost_pool<auction::Character,_int,_int,_int>::object_pool_by_boost_pool
            (this_00,0x800);
  this->CharacterPool = this_00;
                    /* try { // try from 0806d465 to 0806d469 has its CatchHandler @ 0806d565 */
  this_01 = operator_new(0x20);
                    /* try { // try from 0806d479 to 0806d47d has its CatchHandler @ 0806d480 */
  nsl::object_pool_by_boost_pool<nsl::ConInterface,_int,_int,_int>::object_pool_by_boost_pool
            (this_01,0x20);
  this->ConInterfacePool = this_01;
                    /* try { // try from 0806d4a4 to 0806d4a8 has its CatchHandler @ 0806d565 */
  this_02 = operator_new(0x20);
                    /* try { // try from 0806d4b8 to 0806d4bc has its CatchHandler @ 0806d4bf */
  nsl::object_pool_by_boost_pool<nsl::TE_Entity<HandlerFor_TE_>,_int,_int,_int>::
  object_pool_by_boost_pool(this_02,0x20);
  this->TimeEntityPool = this_02;
                    /* try { // try from 0806d4e3 to 0806d4e7 has its CatchHandler @ 0806d565 */
  this_03 = operator_new(0x20);
                    /* try { // try from 0806d4f7 to 0806d4fb has its CatchHandler @ 0806d4fe */
  nsl::object_pool_by_boost_pool<nsl::InternalMsg,_int,_int,_int>::object_pool_by_boost_pool
            (this_03,0x20);
  this->InternalMsgPool = this_03;
  this->pool_check_character = 0;
  this->pool_check_conInter = 0;
  this->pool_check_timeEntity = 0;
  this->pool_check_timeInternal = 0;
  this->pool_check_interPool = 0;
  this->pool_check_cmdInter = 0;
  return;
}

// Address: 0x806d598
// Name: GameDataPool::createCharacter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:30
// Evidence: ev_a444af434eba990e3b50c29cb061a916e0c82c89bac24ea411bbc68cfb002b73
/* DWARF original prototype: Character * createCharacter(GameDataPool * this) */

Character * __thiscall GameDataPool::createCharacter(GameDataPool *this)

{
  uint characKey;
  Character *pCVar1;
  ThreadLock *in_lock_;
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_14;
  Character *local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: Character * r@[???] */
  in_lock_ = &this->CharacPoolLock;
  nsl::TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock(&local_14,in_lock_);
                    /* try { // try from 0806d5be to 0806d5f0 has its CatchHandler @ 0806d605 */
  local_10 = nsl::object_pool_by_boost_pool<auction::Character,_int,_int,_int>::construct
                       (this->CharacterPool);
  characKey = uniqueCharacKey;
  if (local_10 == (Character *)0x0) {
    pCVar1 = (Character *)0x0;
  }
  else {
    in_lock_ = (ThreadLock *)uniqueCharacKey;
    uniqueCharacKey = uniqueCharacKey + 1;
    auction::Character::setCharacKey(local_10,characKey);
    this->pool_check_character = this->pool_check_character + 1;
    pCVar1 = local_10;
  }
  nsl::TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_14,(int)in_lock_);
  return pCVar1;
}

// Address: 0x806d634
// Name: GameDataPool::destroyCharacter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:49
// Evidence: ev_d9991879153a3ec78f47dee5aaf43616f877aeca4c3cae8ce4e6801a7de2148a
/* DWARF original prototype: void destroyCharacter(GameDataPool * this, Character * pCharactor) */

void __thiscall GameDataPool::destroyCharacter(GameDataPool *this,Character *pCharactor)

{
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_10;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???] */
  nsl::TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
            (&local_10,&this->CharacPoolLock);
                    /* try { // try from 0806d661 to 0806d665 has its CatchHandler @ 0806d687 */
  nsl::object_pool_by_boost_pool<auction::Character,_int,_int,_int>::free
            (this->CharacterPool,pCharactor);
  this->pool_check_character = this->pool_check_character - 1;
  nsl::TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock
            (&local_10,(int)pCharactor);
  return;
}

// Address: 0x806d6a2
// Name: GameDataPool::createConInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:64
// Evidence: ev_7d7c38d69886aa2f894f690a77154f19c021e0595d5e41a8238505a40f276f3b
/* DWARF original prototype: ConInterface * createConInfo(GameDataPool * this, int direction, char *
   remote_ip_, int remote_port_, ENUM_DATA_TYPE send_data_type_, ENUM_DATA_TYPE recv_data_type_,
   bool need_to_recon_) */

ConInterface * __thiscall
GameDataPool::createConInfo
          (GameDataPool *this,int direction,char *remote_ip_,int remote_port_,
          ENUM_DATA_TYPE send_data_type_,ENUM_DATA_TYPE recv_data_type_,bool need_to_recon_)

{
  ConInterface *this_00;
  
                    /* Unresolved local var: ConInterface * r@[???] */
  this_00 = nsl::object_pool_by_boost_pool<nsl::ConInterface,_int,_int,_int>::construct
                      (this->ConInterfacePool);
  nsl::ConInterface::setInfo
            (this_00,direction,remote_ip_,remote_port_,send_data_type_,recv_data_type_,
             need_to_recon_);
  this->pool_check_conInter = this->pool_check_conInter + 1;
  return this_00;
}

// Address: 0x806d70a
// Name: GameDataPool::destroyConInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:79
// Evidence: ev_5cdb77620e4af5344873bc05eb0d38588019bec26bee185012f404e2d0c353dc
/* DWARF original prototype: void destroyConInfo(GameDataPool * this, ConInterface * pConInterface)
    */

void __thiscall GameDataPool::destroyConInfo(GameDataPool *this,ConInterface *pConInterface)

{
  nsl::object_pool_by_boost_pool<nsl::ConInterface,_int,_int,_int>::free
            (this->ConInterfacePool,pConInterface);
  this->pool_check_conInter = this->pool_check_conInter - 1;
  return;
}

// Address: 0x806d736
// Name: GameDataPool::createTimeEntity
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:89
// Evidence: ev_59c0ee55830cfdc32b2fa43ddd8ad96d320cd455623406af49cabd557e2f5ba1
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: TE_Entity<HandlerFor_TE_> * createTimeEntity(GameDataPool * this) */

TE_Entity<HandlerFor_TE_> * __thiscall GameDataPool::createTimeEntity(GameDataPool *this)

{
  TE_Entity<HandlerFor_TE_> *this_00;
  InternalMsg *in_arg;
  
                    /* Unresolved local var: TE_Entity<HandlerFor_TE_> * r@[???] */
  this_00 = nsl::object_pool_by_boost_pool<nsl::TE_Entity<HandlerFor_TE_>,_int,_int,_int>::construct
                      (this->TimeEntityPool);
  in_arg = nsl::object_pool_by_boost_pool<nsl::InternalMsg,_int,_int,_int>::construct
                     (this->InternalMsgPool);
  nsl::ITimeEntity::setArg(&this_00->super_ITimeEntity,in_arg);
  this->pool_check_timeEntity = this->pool_check_timeEntity + 1;
  this->pool_check_timeInternal = this->pool_check_timeInternal + 1;
  return this_00;
}

// Address: 0x806d794
// Name: GameDataPool::destroyTimeEntity
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:102
// Evidence: ev_09dcc4e673dc5a5d851251bad83ab33122ad20198752f4b2f580dd22aa94f2f4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void destroyTimeEntity(GameDataPool * this, void * pTimeEntity) */

void __thiscall GameDataPool::destroyTimeEntity(GameDataPool *this,void *pTimeEntity)

{
  InternalMsg *p;
  
  p = nsl::ITimeEntity::getArg(pTimeEntity);
  nsl::object_pool_by_boost_pool<nsl::InternalMsg,_int,_int,_int>::free(this->InternalMsgPool,p);
  nsl::object_pool_by_boost_pool<nsl::TE_Entity<HandlerFor_TE_>,_int,_int,_int>::free
            (this->TimeEntityPool,pTimeEntity);
  this->pool_check_timeEntity = this->pool_check_timeEntity - 1;
  this->pool_check_timeInternal = this->pool_check_timeInternal - 1;
  return;
}

// Address: 0x806d7f2
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:111
// Evidence: ev_f61c909f62b9b6d23c763b99524b590ffc5b2e9c741723d8e40c3e5268548c5e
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
  }
  return;
}

// Address: 0x806d8b4
// Name: _GLOBAL__I__ZN12GameDataPoolC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/GameDataPool.cpp:111
// Evidence: ev_57bb8469657d4dc74b6a20ad0573293470dd943799f0386d013f4bbfe6b4f891
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN12GameDataPoolC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

