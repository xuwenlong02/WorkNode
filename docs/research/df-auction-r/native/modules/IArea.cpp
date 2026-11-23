/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a2758
// Name: nsl::IArea::getMemberNum
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:8
// Evidence: ev_2483f06a9339030822c751a7dca7884147e8c8715572f76745841f15a327e279
/* DWARF original prototype: int getMemberNum(IArea * this) */

int __thiscall nsl::IArea::getMemberNum(IArea *this)

{
  size_t sVar1;
  
  sVar1 = std::
          map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
          ::size(&this->mMapObj);
  return sVar1;
}

// Address: 0x80a276e
// Name: nsl::IArea::regist
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:18
// Evidence: ev_00b663d81306133c408893e08ca35e6752a8c96d210a9e016b069a3a6220e210
/* DWARF original prototype: bool regist(IArea * this, uint id, ISession * obj) */

bool __thiscall nsl::IArea::regist(IArea *this,uint id,ISession *obj)

{
  uint uVar1;
  TraceLog *this_00;
  pair<std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>,_bool> local_2c;
  undefined1 local_24 [16];
  pair<unsigned_int,_nsl::ISession*> local_14;
  
                    /* Unresolved local var:
                       pair<std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>,_bool>
                       ret@[???] */
  std::pair<std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>,_bool>::pair
            (&local_2c);
  std::make_pair<unsigned_int&,_nsl::ISession*&>(&local_14,&id,&obj);
  std::pair<const_unsigned_int,_nsl::ISession*>::pair<unsigned_int,_nsl::ISession*>
            ((pair<const_unsigned_int,_nsl::ISession*> *)(local_24 + 8),&local_14);
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::insert((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
            *)local_24,(pair<const_unsigned_int,_nsl::ISession*> *)&this->mMapObj);
  std::pair<std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>,_bool>::operator=
            (&local_2c,
             (pair<std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>,_bool> *)
             local_24);
  uVar1 = id;
  if (local_2c.second == false) {
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"IArea Insert Fail-%d, %x\n",uVar1,this);
  }
  return local_2c.second != false;
}

// Address: 0x80a2824
// Name: nsl::IArea::unregist
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:52
// Evidence: ev_b6cc321b41cf9120c8aadd88dbe6fe3879532ae674638c39cc9675981206749b
/* DWARF original prototype: void unregist(IArea * this, uint id) */

void __thiscall nsl::IArea::unregist(IArea *this,uint id)

{
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::erase(&this->mMapObj,&id);
  return;
}

// Address: 0x80a2842
// Name: nsl::IArea::notifyAllAreaMember
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:61
// Evidence: ev_40e54c83a9181d4c30fa96afe9ac94a87ad06f4b5d5188c6d9038405f14346bc
/* DWARF original prototype: void notifyAllAreaMember(IArea * this) */

void __thiscall nsl::IArea::notifyAllAreaMember(IArea *this)

{
  bool bVar1;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_10 [3];
  
                    /* Unresolved local var: MAP_OBJECTS_ITER mapIter@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::_Rb_tree_iterator
            (&local_14);
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::begin((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
           *)local_20);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
    ::end((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
           *)local_10);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator!=
                      (&local_14,local_10);
    if (!bVar1) break;
    std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator++(&local_14);
  }
  return;
}

// Address: 0x80a28ae
// Name: nsl::IArea::isIterEnd
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:79
// Evidence: ev_2496bdbf9713108f7acfc1f56ffbd766b4f2d072d70eb25620fec292b2ddca52
/* DWARF original prototype: bool isIterEnd(IArea * this, MAP_OBJECTS_ITER iter) */

bool __thiscall nsl::IArea::isIterEnd(IArea *this,MAP_OBJECTS_ITER iter)

{
  bool bVar1;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_10 [3];
  
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::end((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator==
                    (&iter,local_10);
  return bVar1;
}

// Address: 0x80a28f0
// Name: nsl::IArea::getBeginIter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:94
// Evidence: ev_660cf0ae2474473429284c69876b90c3646b21f7daab1d8e6d69be585cdf81c7
/* DWARF original prototype: MAP_OBJECTS_ITER getBeginIter(IArea * this) */

MAP_OBJECTS_ITER __thiscall nsl::IArea::getBeginIter(IArea *this)

{
  int in_stack_00000008;
  undefined4 local_10;
  
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::begin((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
           *)&stack0xfffffff0);
  *(undefined4 *)(in_stack_00000008 + 0x1c) = local_10;
  this->_vptr_IArea = *(_func_int_varargs ***)(in_stack_00000008 + 0x1c);
  return (MAP_OBJECTS_ITER)(_Base_ptr)this;
}

// Address: 0x80a2932
// Name: nsl::IArea::getValueFromIter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:107
// Evidence: ev_cc13f57e821f28473ab0c1c334783b57637ca1ab48e4b27758b13c69b14f9850
/* DWARF original prototype: ISession * getValueFromIter(IArea * this, MAP_OBJECTS_ITER iter) */

ISession * __thiscall nsl::IArea::getValueFromIter(IArea *this,MAP_OBJECTS_ITER iter)

{
  pair<const_unsigned_int,_nsl::ISession*> *ppVar1;
  
  ppVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator->(&iter)
  ;
  return ppVar1->second;
}

// Address: 0x80a2948
// Name: nsl::IArea::getMemberAt
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:116
// Evidence: ev_2476307e4fb094b82694f138c0a9e13dc4593daed997673498f56614a7ae85eb
/* DWARF original prototype: ISession * getMemberAt(IArea * this, uint id) */

ISession * __thiscall nsl::IArea::getMemberAt(IArea *this,uint id)

{
  bool bVar1;
  pair<const_unsigned_int,_nsl::ISession*> *ppVar2;
  ISession *pIVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_10 [3];
  
                    /* Unresolved local var: MAP_OBJECTS_ITER mapIter@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::_Rb_tree_iterator
            (&local_14);
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::find((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
          *)local_20,(uint *)&this->mMapObj);
  local_14._M_node = local_20[0];
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::end((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator!=
                    (&local_14,local_10);
  if (bVar1) {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator->
                       (&local_14);
    pIVar3 = ppVar2->second;
  }
  else {
    pIVar3 = (ISession *)0x0;
  }
  return pIVar3;
}

// Address: 0x80a29c4
// Name: nsl::IArea::getMemberFirst
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:137
// Evidence: ev_30b2e034135f6d543b9dde27156851d551debafb3bcfe17ebbcccdcb489619f6
/* DWARF original prototype: ISession * getMemberFirst(IArea * this) */

ISession * __thiscall nsl::IArea::getMemberFirst(IArea *this)

{
  bool bVar1;
  ISession *pIVar2;
  pair<const_unsigned_int,_nsl::ISession*> *ppVar3;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_1c;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_18;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> local_10 [3];
  
                    /* Unresolved local var: MAP_OBJECTS_ITER mapIter@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::_Rb_tree_iterator
            (&local_1c);
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::end((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
         *)&local_18);
  std::
  map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
  ::begin((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
           *)&local_14);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator==
                    (&local_14,&local_18);
  if (bVar1) {
    pIVar2 = (ISession *)0x0;
  }
  else {
    std::
    map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
    ::begin((map<unsigned_int,_nsl::ISession*,_std::less<unsigned_int>,_std::allocator<std::pair<const_unsigned_int,_nsl::ISession*>_>_>
             *)local_10);
    ppVar3 = std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator->
                       (local_10);
    pIVar2 = ppVar3->second;
  }
  return pIVar2;
}

// Address: 0x80a2a4a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:151
// Evidence: ev_6fe9210e7af5fb295c397df1ccb043a2c41e675cdc6127ab455e11e8a8c38b66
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

// Address: 0x80a2ac7
// Name: _GLOBAL__I__ZN3nsl5IArea12getMemberNumEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/IArea.cpp:151
// Evidence: ev_877314a0551af5f528ed2a373c8e7ea5815bb776470f05b428c38eaaad1ce022
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl5IArea12getMemberNumEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

