/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806e358
// Name: HandlerFor_DB_::DecryptPassword
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:48
// Evidence: ev_f8d467a1de73124f01b2e7c9458ffbd6f2d5b4f3cf014db10f2e4699b243cb87
/* DWARF original prototype: void DecryptPassword(HandlerFor_DB_ * this, char * pInput, char *
   pOutput) */

void __thiscall HandlerFor_DB_::DecryptPassword(HandlerFor_DB_ *this,char *pInput,char *pOutput)

{
  bool bVar1;
  TraceLog *this_00;
  uchar local_8c [64];
  char local_4c [72];
  
                    /* Unresolved local var: char[64] p_decrypt_result@[???]
                       Unresolved local var: uchar[64] p_binary_decrypt_result@[???] */
  memset(local_4c,0,0x40);
  memset(local_8c,0,0x40);
  memset(pOutput,0,0x15);
  bVar1 = DNFFLibWrapper::Hex2Binary(pInput,local_8c,0x18);
  if (!bVar1) {
    this_00 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(this_00,7,"Fail to decrypt DB Password for %s",pInput);
    printf("Fail to decrypt DB Password for %s\n",pInput);
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  nsl::CTEA::Decrypt(&this->mTEA,(char *)local_8c,local_4c,0x18);
  strncpy(pOutput,local_4c,0x14);
  return;
}

// Address: 0x806e462
// Name: HandlerFor_DB_::GetYYYYMM
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:70
// Evidence: ev_325d62561c433e2db34e3b20870b41f1a03a6f36a37d3ee68f6d293c63f024ac
/* DWARF original prototype: char * GetYYYYMM(HandlerFor_DB_ * this) */

char * __thiscall HandlerFor_DB_::GetYYYYMM(HandlerFor_DB_ *this)

{
  time_t local_14;
  tm *local_10;
  
                    /* Unresolved local var: time_t current_time@[???]
                       Unresolved local var: tm * now_tm@[???] */
  time(&local_14);
  local_10 = localtime(&local_14);
  snprintf(GetYYYYMM::lexical_block_0::yyyymm,8,"%d%02d",local_10->tm_year + 0x76c,
           local_10->tm_mon + 1);
  return GetYYYYMM::lexical_block_0::yyyymm;
}

// Address: 0x806e4c0
// Name: HandlerFor_DB_::init
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:83
// Evidence: ev_219d6de4989f5841d1efd47558fbbbea8f0624069ac37315cf1533f7a6a1cb17
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: void init(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::init(HandlerFor_DB_ *this)

{
  Script *pSVar1;
  char *pcVar2;
  DBConnection *pDVar3;
  uint uVar4;
  char *pcVar5;
  char *pcVar6;
  TraceLog *pTVar7;
  char local_3e [21];
  undefined1 local_29;
  int local_28;
  int local_24;
  undefined1 local_1d;
  
                    /* Unresolved local var: bool ret@[???]
                       Unresolved local var: char[21] p_db_password@[???] */
  nsl::IHandler::init((IHandler *)this);
                    /* Unresolved local var: int i@[???] */
  for (local_28 = 0; local_28 < 0x7e; local_28 = local_28 + 1) {
    this->mArrayFunc[local_28].__pfn = (_func___thiscall_DWORD_IDBHandler_ptr_CMsgCell_ptr *)0x0;
    this->mArrayFunc[local_28].__delta = 0;
  }
  registFuncMap(this);
  TeaInitialize(this);
  puts("\n=====================DB config check=========================");
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,3);
  printf("Game DB IP      : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,4);
  printf("Game DB PORT    : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,5);
  printf("Game DB Account : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,6);
  printf("Game DB Password: %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,7);
  printf("Game DB Name    : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,8);
  printf("Auction DB IP      : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,9);
  printf("Auction DB PORT    : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,10);
  printf("Auction DB Account : %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,0xb);
  printf("Auction DB Password: %s\n",pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,0xc);
  printf("Auction DB Name    : %s\n",pcVar2);
  puts("=====================DB config check=========================\n");
  local_29 = 0;
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,6);
  DecryptPassword(this,pcVar2,local_3e);
  pDVar3 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,0);
  nsl::DBConnection::set_charset_name_option(pDVar3);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,4);
  uVar4 = atoi(pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,5);
  pSVar1 = nsl::G_Script();
  pcVar5 = nsl::Script::findCharValue(pSVar1,1,7);
  pSVar1 = nsl::G_Script();
  pcVar6 = nsl::Script::findCharValue(pSVar1,1,3);
  pDVar3 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,0);
  local_29 = nsl::DBConnection::open(pDVar3,pcVar6,pcVar5,pcVar2,local_3e,uVar4);
  if (!(bool)local_29) {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"Fail to open GameDB. process exits.");
    puts("***************Fail to open GameDB. process exits.***************");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,0xb);
  DecryptPassword(this,pcVar2,local_3e);
  pDVar3 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  nsl::DBConnection::set_charset_name_option(pDVar3);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,9);
  uVar4 = atoi(pcVar2);
  pSVar1 = nsl::G_Script();
  pcVar2 = nsl::Script::findCharValue(pSVar1,1,10);
  pSVar1 = nsl::G_Script();
  pcVar5 = nsl::Script::findCharValue(pSVar1,1,0xc);
  pSVar1 = nsl::G_Script();
  pcVar6 = nsl::Script::findCharValue(pSVar1,1,8);
  pDVar3 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_29 = nsl::DBConnection::open(pDVar3,pcVar6,pcVar5,pcVar2,local_3e,uVar4);
  if (!(bool)local_29) {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,7,"Fail to open AuctionDB. process exits.");
    puts("***************Fail to open AuctionDB. process exits.************");
                    /* WARNING: Subroutine does not return */
    exit(2);
  }
                    /* Unresolved local var: int i@[???] */
  for (local_24 = 0; local_24 < 2; local_24 = local_24 + 1) {
                    /* Unresolved local var: bool b_result@[???] */
    pDVar3 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,local_24);
    local_1d = nsl::DBConnection::set_reconnect_option(pDVar3);
    if (!(bool)local_1d) {
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::errorLog(pTVar7,"DB Category no.%d : set MYSQL_OPT_RECONNECT Error",local_24);
    }
  }
  return;
}

// Address: 0x806ea18
// Name: HandlerFor_DB_::GetAuctionMainFetchResult
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:233
// Evidence: ev_6c9423a522b9c7fb8f9633942077cf9f125386f4b76b1e92e67ce9892d2c0b51
/* DWARF original prototype: bool GetAuctionMainFetchResult(HandlerFor_DB_ * this, DBConnection *
   db, LPDBTR_AUCTION_DB_GET_REGISTED_ITEM pContext) */

bool __thiscall
HandlerFor_DB_::GetAuctionMainFetchResult
          (HandlerFor_DB_ *this,DBConnection *db,LPDBTR_AUCTION_DB_GET_REGISTED_ITEM pContext)

{
  int iVar1;
  bool bVar2;
  uchar local_13;
  byte local_12;
  undefined1 local_11;
  int local_10;
  
                    /* Unresolved local var: bool bRet@[???]
                       Unresolved local var: int i@[???]
                       Unresolved local var: uchar upgrade@[???]
                       Unresolved local var: uchar seal_cnt@[???] */
  local_10 = 1;
  local_11 = nsl::DBConnection::get_int64(db,0,&pContext->auction_id);
  if ((bool)local_11) {
    iVar1 = local_10 + 1;
    local_10 = local_10 + 2;
    local_11 = nsl::DBConnection::get_long(db,iVar1,&pContext->expire_time);
    iVar1 = local_10;
    if ((bool)local_11) {
      local_10 = local_10 + 1;
      local_11 = nsl::DBConnection::get_int(db,iVar1,&pContext->owner_id);
      iVar1 = local_10;
      if ((bool)local_11) {
        local_10 = local_10 + 1;
        local_11 = nsl::DBConnection::get_str(db,iVar1,pContext->owner_name,0xc);
        iVar1 = local_10;
        if ((bool)local_11) {
          *(undefined1 *)&pContext->buyer_id = 0;
          local_10 = local_10 + 1;
          local_11 = nsl::DBConnection::get_int(db,iVar1,&pContext->buyer_id);
          iVar1 = local_10;
          if ((bool)local_11) {
            local_10 = local_10 + 1;
            local_11 = nsl::DBConnection::get_str(db,iVar1,pContext->buyer_name,0xc);
            iVar1 = local_10;
            if ((bool)local_11) {
              *(undefined1 *)&pContext->price = 0;
              local_10 = local_10 + 1;
              local_11 = nsl::DBConnection::get_int(db,iVar1,&pContext->price);
              iVar1 = local_10;
              if ((bool)local_11) {
                local_10 = local_10 + 1;
                local_11 = nsl::DBConnection::get_int(db,iVar1,&pContext->instant_price);
                iVar1 = local_10;
                if ((bool)local_11) {
                  local_10 = local_10 + 1;
                  local_11 = nsl::DBConnection::get_bool(db,iVar1,&(pContext->item_info).seal);
                  iVar1 = local_10;
                  if ((bool)local_11) {
                    local_10 = local_10 + 1;
                    local_11 = nsl::DBConnection::get_ulong(db,iVar1,&(pContext->item_info).item_id)
                    ;
                    iVar1 = local_10;
                    if ((bool)local_11) {
                      local_10 = local_10 + 1;
                      local_11 = nsl::DBConnection::get_int
                                           (db,iVar1,&(pContext->item_info).add_info);
                      iVar1 = local_10;
                      if ((bool)local_11) {
                        local_10 = local_10 + 1;
                        local_11 = nsl::DBConnection::get_ubyte(db,iVar1,&local_12);
                        iVar1 = local_10;
                        if ((bool)local_11) {
                          local_10 = local_10 + 1;
                          local_11 = nsl::DBConnection::get_ubyte
                                               (db,iVar1,&(pContext->item_info).abilityType_);
                          iVar1 = local_10;
                          if ((bool)local_11) {
                            local_10 = local_10 + 1;
                            local_11 = nsl::DBConnection::get_ushort
                                                 (db,iVar1,&(pContext->item_info).abilityValue_);
                            iVar1 = local_10;
                            if ((bool)local_11) {
                              local_10 = local_10 + 1;
                              local_11 = nsl::DBConnection::get_ubyte(db,iVar1,&local_13);
                              iVar1 = local_10;
                              if ((bool)local_11) {
                                local_10 = local_10 + 1;
                                local_11 = nsl::DBConnection::get_ushort
                                                     (db,iVar1,&(pContext->item_info).endurance);
                                iVar1 = local_10;
                                if ((bool)local_11) {
                                  local_10 = local_10 + 1;
                                  local_11 = nsl::DBConnection::get_ulong
                                                       (db,iVar1,&(pContext->item_info).extendInfo);
                                  iVar1 = local_10;
                                  if ((bool)local_11) {
                                    local_10 = local_10 + 1;
                                    local_11 = nsl::DBConnection::get_ubyte
                                                         (db,iVar1,&pContext->owner_type);
                                    iVar1 = local_10;
                                    if ((bool)local_11) {
                                      local_10 = local_10 + 1;
                                      local_11 = nsl::DBConnection::get_uint
                                                           (db,iVar1,&pContext->black_point);
                                      iVar1 = local_10;
                                      if ((bool)local_11) {
                                        local_10 = local_10 + 1;
                                        local_11 = nsl::DBConnection::get_int
                                                             (db,iVar1,&pContext->unit_price);
                                        iVar1 = local_10;
                                        if ((bool)local_11) {
                                          local_10 = local_10 + 1;
                                          local_11 = nsl::DBConnection::get_binary
                                                               (db,iVar1,&(pContext->item_info).
                                                                          guid_,10);
                                          iVar1 = local_10;
                                          if ((bool)local_11) {
                                            local_10 = local_10 + 1;
                                            local_11 = nsl::DBConnection::get_binary
                                                                 (db,iVar1,&(pContext->item_info).
                                                                            random_option_,0xe);
                                            iVar1 = local_10;
                                            if ((bool)local_11) {
                                              (pContext->item_info).field_2.uniItemAttr =
                                                   (pContext->item_info).field_2.uniItemAttr & 0xe0
                                                   | local_12 & 0x1f;
                                              (pContext->item_info).field_2.uniItemAttr =
                                                   (pContext->item_info).field_2.uniItemAttr & 0x1f
                                                   | local_13 << 5;
                                              local_10 = local_10 + 1;
                                              local_11 = nsl::DBConnection::get_longlong
                                                                   (db,iVar1,(longlong *)
                                                                             &pContext->
                                                                              _reg_roi_category_key)
                                              ;
                                              iVar1 = local_10;
                                              if ((bool)local_11) {
                                                local_10 = local_10 + 1;
                                                local_11 = nsl::DBConnection::get_int
                                                                     (db,iVar1,&(pContext->
                                                                                                                                                                
                                                  _reg_roi_category_key).field_1._low_category_key);
                                                iVar1 = local_10;
                                                if ((bool)local_11) {
                                                  local_10 = local_10 + 1;
                                                  local_11 = nsl::DBConnection::get_str
                                                                       (db,iVar1,pContext->
                                                                                 owner_nexon_id,0x20
                                                                       );
                                                  iVar1 = local_10;
                                                  if ((bool)local_11) {
                                                    local_10 = local_10 + 1;
                                                    local_11 = nsl::DBConnection::get_ubyte
                                                                         (db,iVar1,&local_12);
                                                    if ((bool)local_11) {
                                                      UpgradeSeparateInfo::SetUpgradeSeparate
                                                                (&(pContext->item_info).
                                                                  separate_info,local_12);
                                                      bVar2 = true;
                                                    }
                                                    else {
                                                      bVar2 = false;
                                                    }
                                                  }
                                                  else {
                                                    bVar2 = false;
                                                  }
                                                }
                                                else {
                                                  bVar2 = false;
                                                }
                                              }
                                              else {
                                                bVar2 = false;
                                              }
                                            }
                                            else {
                                              bVar2 = false;
                                            }
                                          }
                                          else {
                                            bVar2 = false;
                                          }
                                        }
                                        else {
                                          bVar2 = false;
                                        }
                                      }
                                      else {
                                        bVar2 = false;
                                      }
                                    }
                                    else {
                                      bVar2 = false;
                                    }
                                  }
                                  else {
                                    bVar2 = false;
                                  }
                                }
                                else {
                                  bVar2 = false;
                                }
                              }
                              else {
                                bVar2 = false;
                              }
                            }
                            else {
                              bVar2 = false;
                            }
                          }
                          else {
                            bVar2 = false;
                          }
                        }
                        else {
                          bVar2 = false;
                        }
                      }
                      else {
                        bVar2 = false;
                      }
                    }
                    else {
                      bVar2 = false;
                    }
                  }
                  else {
                    bVar2 = false;
                  }
                }
                else {
                  bVar2 = false;
                }
              }
              else {
                bVar2 = false;
              }
            }
            else {
              bVar2 = false;
            }
          }
          else {
            bVar2 = false;
          }
        }
        else {
          bVar2 = false;
        }
      }
      else {
        bVar2 = false;
      }
    }
    else {
      bVar2 = false;
    }
  }
  else {
    bVar2 = false;
  }
  return bVar2;
}

// Address: 0x806f06c
// Name: HandlerFor_DB_::onAUCTION_DB_GET_REGISTED_ITEM
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:344
// Evidence: ev_b61ad08f9b8acc30f61e6465e6e8bf0e209dca1a48182e4f09edfbdd4e8eb5be
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD onAUCTION_DB_GET_REGISTED_ITEM(HandlerFor_DB_ * this, CMsgCell *
   pCell) */

DWORD __thiscall
HandlerFor_DB_::onAUCTION_DB_GET_REGISTED_ITEM(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  uchar userType;
  undefined4 uVar1;
  long expireTime;
  int unitPrice;
  uint black_point;
  int instantPrice;
  int price;
  int ownerId;
  __int64 _Var2;
  size_t sVar3;
  MAP_OBJECTS_ITER MVar4;
  bool bVar5;
  TraceLog *pTVar6;
  STItemInfo *pSVar7;
  __int64 *auctionId;
  char *owner_nexon_id;
  ROI_Category *_roi_category_key;
  char *ownerName;
  char *pcVar8;
  int iVar9;
  ulong uVar10;
  Auction *pAVar11;
  Zone *pZVar12;
  PAY_TYPE PVar13;
  TCPUser *pTVar14;
  CommonDataPool *pCVar15;
  int in_GS_OFFSET;
  undefined1 local_bc [24];
  undefined1 local_a4 [24];
  size_t local_8c;
  MAP_OBJECTS_ITER local_88;
  short local_84;
  short local_82;
  uint local_80;
  stAvatarExpansionInfo_t local_7a;
  stAvatarEmblemInfo_t local_76;
  DBConnection *local_58;
  DBConnection *local_54;
  uint local_50;
  LPDBTR_AUCTION_DB_GET_REGISTED_ITEM local_4c;
  int local_48;
  char local_41;
  char *local_40;
  GSArea *local_3c;
  uint local_38;
  undefined4 local_34;
  ISession *local_30;
  Message *local_2c;
  CMsgCell *local_28;
  Message *local_24;
  CMsgCell *local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: DBConnection * game_db@[???]
                       Unresolved local var: int item_category_temp@[???]
                       Unresolved local var: stAvatarEmblemInfo_t emblem_info_struct@[???]
                       Unresolved local var: stAvatarExpansionInfo_t expansion_info_struct@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_GET_REGISTED_ITEM pContext@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: bool bRet@[???]
                       Unresolved local var: uint history_db_count@[???]
                       Unresolved local var: char * yyyymm@[???]
                       Unresolved local var: GSArea * pArea@[???] */
  pTVar6 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar6,5,"In  onAUCTION_DB_GET_REGISTED_ITEM");
  local_58 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_54 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,0);
  local_4c = (LPDBTR_AUCTION_DB_GET_REGISTED_ITEM)nsl::CMsgCell::GetDBTr(pCell);
  nsl::DBConnection::set_query
            (local_58,
             "seLect auction_id, occ_time, expire_time, owner_id, owner_name, buyer_id, buyer_name, price, instant_price, seal_flag, item_id, add_info, upgrade, amplify_option, amplify_value, seal_cnt, endurance, extend_info, owner_type, black_point, unit_price, item_guid, random_option, roi_high_key, roi_low_key, owner_nexon_id,seperate_upgrade from auction_main order by expire_time"
            );
  local_48 = nsl::DBConnection::exec(local_58,true);
  local_41 = '\x01';
  if (local_48 != 0) {
    pTVar6 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar6,7,
               "Fail to exec(select * from auction_main order by expire_time). process exits.");
    puts(
        "***************Fail to exec(select * from auction_main order by expire_time). process exits.************"
        );
                    /* WARNING: Subroutine does not return */
    exit(5);
  }
                    /* Unresolved local var: uint row@[???] */
  local_38 = 0;
  local_48 = 0;
  do {
    uVar10 = nsl::DBConnection::get_n_rows(local_58);
    if (uVar10 <= local_38) {
LAB_0806f72f:
      if (local_41 != '\x01') {
        pTVar6 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar6,7,"onAUCTION_DB_GET_REGISTED_ITEM, Fail to fatch(). process exits.");
        puts(
            "onAUCTION_DB_GET_REGISTED_ITEM, ***************Fail to fatch(). process exits.************"
            );
                    /* WARNING: Subroutine does not return */
        exit(4);
      }
      local_80 = 0;
      local_40 = GetYYYYMM(this);
      nsl::DBConnection::set_query(local_58,"seLect count(*) from auction_history_%s",local_40);
      local_48 = nsl::DBConnection::exec(local_58,true);
      if (local_48 != 0) {
        pTVar6 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar6,7,"Fail to exec(select count(*) from auction_history). process exits.");
        puts(
            "***************Fail to exec(select count(*) from auction_history). process exits.************"
            );
                    /* WARNING: Subroutine does not return */
        exit(9);
      }
      local_41 = nsl::DBConnection::fetch(local_58);
      if (!(bool)local_41) {
        pTVar6 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog(pTVar6,7,"ERROR, db->fetch(), select count(*) from auction_history");
        puts("***************ERROR, db->fetch(), select count(*) from auction_history************");
                    /* WARNING: Subroutine does not return */
        exit(6);
      }
      nsl::DBConnection::get_uint(local_58,0,&local_80);
      if (local_80 != 0) {
                    /* Unresolved local var: __int64 history_max_auction_id@[???] */
        local_8c = 0;
        local_88._M_node = (_Base_ptr)0x0;
        nsl::DBConnection::set_query
                  (local_58,"seLect max(auction_id) from auction_history_%s",local_40);
        local_48 = nsl::DBConnection::exec(local_58,true);
        if (local_48 != 0) {
          pTVar6 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog
                    (pTVar6,7,
                     "Fail to exec(select max(auction_id) from auction_history). process exits.");
          puts(
              "***************Fail to exec(select max(auction_id) from auction_history). process exits.************"
              );
                    /* WARNING: Subroutine does not return */
          exit(8);
        }
        uVar10 = nsl::DBConnection::get_n_rows(local_58);
        if (uVar10 == 1) {
          local_41 = nsl::DBConnection::fetch(local_58);
          if (!(bool)local_41) {
            pTVar6 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog(pTVar6,7,"ERROR, db->fetch(), max(auction_id) from history");
            puts("***************ERROR, db->fetch(), max(auction_id) from history************");
                    /* WARNING: Subroutine does not return */
            exit(7);
          }
          local_41 = nsl::DBConnection::get_int64(local_58,0,(__int64 *)&local_8c);
          MVar4._M_node = local_88._M_node;
          sVar3 = local_8c;
          if (!(bool)local_41) {
            return 1;
          }
          pAVar11 = G_Auction();
          Auction::SetMaxHistoryAuctionId(pAVar11,CONCAT44(MVar4._M_node,sVar3));
        }
      }
      pZVar12 = G_Zone();
      local_3c = (GSArea *)pZVar12->mArea[0];
      GSArea::SetServiceRunning(local_3c,true);
                    /* Unresolved local var: Character * pCharacter@[???] */
      pAVar11 = G_Auction();
      PVar13 = Auction::GetPayType(pAVar11);
      if (PVar13 == PAY_TYPE_POINT) {
                    /* Unresolved local var: PCK_AUCTION_SERVICE_AVAILABLE_PG pck@[???]
                       Unresolved local var: MAP_OBJECTS_ITER iter@[???] */
        PCK_AUCTION_SERVICE_AVAILABLE_PG::PCK_AUCTION_SERVICE_AVAILABLE_PG
                  ((PCK_AUCTION_SERVICE_AVAILABLE_PG *)(local_a4 + 6));
        nsl::IArea::getBeginIter((IArea *)local_a4);
        while (bVar5 = nsl::IArea::isIterEnd
                                 (&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_a4._0_4_), !bVar5)
        {
                    /* Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          local_30 = nsl::IArea::getValueFromIter
                               (&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_a4._0_4_);
          pTVar14 = nsl::ISession::getTCPUser(local_30);
          pCVar15 = nsl::DataPools::getCommonDataPool
                              (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_2c = nsl::CommonDataPool::getSendMessage(pCVar15,pTVar14);
          local_28 = nsl::Message::getCellFromMessage(local_2c);
          nsl::CMsgCell::operator<<(local_28,(LPPACKET_HEADER)(local_a4 + 6));
          nsl::CMsgCell::PAD(local_28);
          nsl::TCPSendThread::PushSendMsg((this->super_IDBHandler).super_IHandler.sendTCP_,local_2c)
          ;
          std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator++
                    ((_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> *)local_a4);
        }
      }
      else {
                    /* Unresolved local var: PCK_AUCTION_SERVICE_AVAILABLE_AG pck@[???]
                       Unresolved local var: MAP_OBJECTS_ITER iter@[???] */
        PCK_AUCTION_SERVICE_AVAILABLE_AG::PCK_AUCTION_SERVICE_AVAILABLE_AG
                  ((PCK_AUCTION_SERVICE_AVAILABLE_AG *)(local_bc + 6));
        nsl::IArea::getBeginIter((IArea *)local_bc);
        while (bVar5 = nsl::IArea::isIterEnd
                                 (&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_bc._0_4_), !bVar5)
        {
                    /* Unresolved local var: Message * pNewMsg@[???]
                       Unresolved local var: CMsgCell * pNewCell@[???] */
          local_30 = nsl::IArea::getValueFromIter
                               (&local_3c->super_IArea,(MAP_OBJECTS_ITER)local_bc._0_4_);
          pTVar14 = nsl::ISession::getTCPUser(local_30);
          pCVar15 = nsl::DataPools::getCommonDataPool
                              (&nsl::pApp->super_DataPools,*(int *)(in_GS_OFFSET + -4));
          local_24 = nsl::CommonDataPool::getSendMessage(pCVar15,pTVar14);
          local_20 = nsl::Message::getCellFromMessage(local_24);
          nsl::CMsgCell::operator<<(local_20,(LPPACKET_HEADER)(local_bc + 6));
          nsl::CMsgCell::PAD(local_20);
          nsl::TCPSendThread::PushSendMsg((this->super_IDBHandler).super_IHandler.sendTCP_,local_24)
          ;
          std::_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_>::operator++
                    ((_Rb_tree_iterator<std::pair<const_unsigned_int,_nsl::ISession*>_> *)local_bc);
        }
      }
      pAVar11 = G_Auction();
      PVar13 = Auction::GetPayType(pAVar11);
      pTVar6 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar6,5,"out onAUCTION_DB_GET_REGISTED_ITEM : paytype(%d)",PVar13);
      return 0;
    }
                    /* Unresolved local var: int field_index@[???] */
    local_41 = nsl::DBConnection::fetch(local_58);
    if (!(bool)local_41) {
      pTVar6 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar6,7,"ERROR, db->fetch()");
      goto LAB_0806f72f;
    }
    local_34 = 0;
    local_41 = GetAuctionMainFetchResult(this,local_58,local_4c);
    if (!(bool)local_41) goto LAB_0806f72f;
    uVar10 = (local_4c->item_info).item_id;
    pAVar11 = G_Auction();
    pSVar7 = Auction::GetItemInfo(pAVar11,uVar10);
    if (pSVar7 == (STItemInfo *)0x0) {
      uVar10 = (local_4c->item_info).item_id;
      _Var2 = local_4c->auction_id;
      uVar1 = *(undefined4 *)((int)&local_4c->auction_id + 4);
      pTVar6 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar6,7,"ERROR, 0904patch_bug, au_id=%llu, item_id=%d, ",(int)_Var2,uVar1,uVar10);
    }
    else {
      pcVar8 = local_4c->buyer_name;
      iVar9 = local_4c->buyer_id;
      expireTime = local_4c->expire_time;
      auctionId = &local_4c->auction_id;
      owner_nexon_id = local_4c->owner_nexon_id;
      _roi_category_key = &local_4c->_reg_roi_category_key;
      unitPrice = local_4c->unit_price;
      black_point = local_4c->black_point;
      instantPrice = local_4c->instant_price;
      price = local_4c->price;
      userType = local_4c->owner_type;
      ownerName = local_4c->owner_name;
      ownerId = local_4c->owner_id;
      pAVar11 = G_Auction();
      local_48 = Auction::RegistItem(pAVar11,ownerId,ownerName,userType,price,instantPrice,
                                     black_point,unitPrice,_roi_category_key,owner_nexon_id,
                                     local_4c->item_info,auctionId,expireTime,iVar9,pcVar8,true);
      if (local_48 != 0) {
        pcVar8 = nsl::GetErrorStr(local_48);
        pTVar6 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar6,7,"Fail to RegistItem() from DB. process exits. %s(%d)",pcVar8,local_48);
        puts("***************Fail to RegistItem() from DB. process exits.************");
                    /* WARNING: Subroutine does not return */
        exit(3);
      }
      uVar10 = (local_4c->item_info).item_id;
      pAVar11 = G_Auction();
      pSVar7 = Auction::GetItemInfo(pAVar11,uVar10);
      local_50 = (uint)pSVar7->category_;
      pAVar11 = G_Auction();
      bVar5 = Auction::IsAvatarCategory(pAVar11,local_50);
      if (bVar5) {
        nsl::DBConnection::set_query
                  (local_54,"seLect jewel_socket, color1, color2 from user_items where ui_id=%d",
                   (local_4c->item_info).add_info);
        iVar9 = nsl::DBConnection::exec(local_54,true);
        if (iVar9 != 0) {
          iVar9 = (local_4c->item_info).add_info;
          pTVar6 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog
                    (pTVar6,7,
                     "Fail to exec(seLect jewel_socket from user_items where ui_id=%d). process exits."
                     ,iVar9);
                    /* WARNING: Subroutine does not return */
          exit(6);
        }
        uVar10 = nsl::DBConnection::get_n_rows(local_54);
        if (uVar10 == 0) {
          memset(&local_76,0,0x1e);
          memset(&local_7a,0,4);
        }
        else {
                    /* Unresolved local var: short color1@[???]
                       Unresolved local var: short color2@[???] */
          local_41 = nsl::DBConnection::fetch(local_54);
          if (!(bool)local_41) {
            iVar9 = (local_4c->item_info).add_info;
            pTVar6 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog(pTVar6,7,"ERROR, game_db->fetch(), avatar ui_id=%d",iVar9);
            goto LAB_0806f72f;
          }
          local_41 = nsl::DBConnection::get_binary(local_54,0,&local_76,0x1e);
          if (!(bool)local_41) {
            iVar9 = (local_4c->item_info).add_info;
            pTVar6 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog(pTVar6,7,"ERROR, game_db->get_binary(), avatar ui_id=%d",iVar9);
            goto LAB_0806f72f;
          }
          local_82 = 0;
          local_41 = nsl::DBConnection::get_short(local_54,1,&local_82);
          if (!(bool)local_41) {
            iVar9 = (local_4c->item_info).add_info;
            pTVar6 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog(pTVar6,7,"ERROR, game_db->get_short(), avatar ui_id=%d",iVar9);
            goto LAB_0806f72f;
          }
          local_84 = 0;
          local_41 = nsl::DBConnection::get_short(local_54,2,&local_84);
          if (!(bool)local_41) {
            iVar9 = (local_4c->item_info).add_info;
            pTVar6 = nsl::G_TraceLog();
            nsl::TraceLog::sysLog(pTVar6,7,"ERROR, game_db->get_short(), avatar ui_id=%d",iVar9);
            goto LAB_0806f72f;
          }
          local_7a.color[0] = local_82;
          local_7a.color[1] = local_84;
        }
        iVar9 = (local_4c->item_info).add_info;
        pAVar11 = G_Auction();
        local_48 = Auction::AddAvatarEmblemInfo(pAVar11,iVar9,&local_76);
        if (local_48 != 0) {
          pcVar8 = nsl::GetErrorStr(local_48);
          pTVar6 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog(pTVar6,7,"ERROR, AddAvatarEmblemInfo(), ret=%s",pcVar8);
          goto LAB_0806f72f;
        }
        iVar9 = (local_4c->item_info).add_info;
        pAVar11 = G_Auction();
        local_48 = Auction::AddAvatarExpansionInfo(pAVar11,iVar9,&local_7a);
        if (local_48 != 0) {
          pcVar8 = nsl::GetErrorStr(local_48);
          pTVar6 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog(pTVar6,7,"ERROR, AddAvatarExpansionInfo(), ret=%s",pcVar8);
          goto LAB_0806f72f;
        }
      }
    }
    local_38 = local_38 + 1;
  } while( true );
}

// Address: 0x806fbf6
// Name: HandlerFor_DB_::onAUCTION_DB_REGIST_ITEM
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:727
// Evidence: ev_754cc4b226a45e8ccb75a8874f224f936c67c2ff58c7446262cddd52bcf03d5c
/* WARNING: Removing unreachable block (ram,0x0806fc97) */
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_REGIST_ITEM(HandlerFor_DB_ * this, CMsgCell * pCell)
    */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_REGIST_ITEM(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  char *pcVar1;
  undefined4 uVar2;
  undefined4 uVar3;
  undefined4 uVar4;
  undefined4 uVar5;
  undefined4 uVar6;
  LPDBTR_HEADER pDVar7;
  byte bVar8;
  TraceLog *pTVar9;
  Auction *pAVar10;
  char *pcVar11;
  uint uVar12;
  uint uVar13;
  bool bVar14;
  char local_7d;
  char local_7c [28];
  char local_60 [4];
  undefined2 auStack_5c [4];
  undefined1 local_53;
  char local_46 [13];
  undefined1 local_39;
  DBConnection *local_2c;
  LPDBTR_HEADER local_28;
  int local_24;
  DWORD local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_REGIST_ITEM pContext@[???]
                       Unresolved local var: char[26] owner_name@[???]
                       Unresolved local var: char[26] buyer_name@[???]
                       Unresolved local var: int expire_time@[???]
                       Unresolved local var: char[29] randomOption@[???]
                       Unresolved local var: int ret@[???] */
  pTVar9 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar9,6,"In  onAUCTION_DB_REGIST_ITEM");
  local_2c = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_28 = nsl::CMsgCell::GetDBTr(pCell);
  pcVar11 = local_46;
  uVar13 = 0x1a;
  bVar14 = ((uint)pcVar11 & 2) != 0;
  if (bVar14) {
    local_46[0] = '\0';
    local_46[1] = '\0';
    pcVar11 = local_46 + 2;
    uVar13 = 0x18;
  }
  uVar12 = 0;
  do {
    pcVar1 = pcVar11 + uVar12;
    pcVar1[0] = '\0';
    pcVar1[1] = '\0';
    pcVar1[2] = '\0';
    pcVar1[3] = '\0';
    uVar12 = uVar12 + 4;
  } while (uVar12 < (uVar13 & 0xfffffffc));
  if (!bVar14) {
    (pcVar11 + uVar12)[0] = '\0';
    (pcVar11 + uVar12)[1] = '\0';
  }
  uVar13 = 0;
  do {
    uVar12 = uVar13;
    *(undefined4 *)((int)auStack_5c + (uVar12 - 4)) = 0;
    uVar13 = uVar12 + 4;
  } while (uVar12 + 4 < 0x18);
  *(undefined2 *)((int)auStack_5c + uVar12) = 0;
  nsl::DBConnection::escape_string(local_2c,local_46,(char *)((int)&local_28[1].mOwnerWorkId + 3));
  nsl::DBConnection::escape_string(local_2c,local_60,&local_28[2].mbWillDelete);
  local_39 = 0;
  local_53 = 0;
  pAVar10 = G_Auction();
  local_24 = Auction::GetExpireTime(pAVar10);
  if (*(int *)&local_28[1].mbWillDelete == -1) {
    pAVar10 = G_Auction();
    local_24 = Auction::GetSystemAuctionExpireTime(pAVar10);
  }
  pcVar11 = &local_7d;
  uVar13 = 0x1d;
  bVar14 = ((uint)pcVar11 & 1) != 0;
  if (bVar14) {
    local_7d = '\0';
    pcVar11 = local_7c;
    uVar13 = 0x1c;
  }
  if (((uint)pcVar11 & 2) != 0) {
    pcVar11[0] = '\0';
    pcVar11[1] = '\0';
    pcVar11 = pcVar11 + 2;
    uVar13 = uVar13 - 2;
  }
  uVar12 = 0;
  do {
    pcVar1 = pcVar11 + uVar12;
    pcVar1[0] = '\0';
    pcVar1[1] = '\0';
    pcVar1[2] = '\0';
    pcVar1[3] = '\0';
    uVar12 = uVar12 + 4;
  } while (uVar12 < (uVar13 & 0xfffffffc));
  pcVar11 = pcVar11 + uVar12;
  if ((uVar13 & 2) != 0) {
    pcVar11[0] = '\0';
    pcVar11[1] = '\0';
    pcVar11 = pcVar11 + 2;
  }
  if (!bVar14) {
    *pcVar11 = '\0';
  }
  DNFFLib::Binary2Hex((uchar *)((int)&local_28[4].sLength + 3),0xe,&local_7d);
  bVar8 = UpgradeSeparateInfo::GetUpgradeSeparate((UpgradeSeparateInfo *)&local_28[5].mOwnerWorkId);
  pDVar7 = local_28 + 7;
  uVar2 = *(undefined4 *)((int)&local_28[6].sLength + 2);
  uVar3 = *(undefined4 *)((int)&local_28[6].userid + 3);
  uVar4 = *(undefined4 *)((int)&local_28[6].mOwnerWorkId + 2);
  uVar5 = *(undefined4 *)((int)&local_28[6].dbId + 3);
  uVar6 = *(undefined4 *)((int)&local_28[6].dbtrId + 3);
  pcVar11 = nsl::DBConnection::blob_to_str(local_2c,0,(void *)((int)&local_28[4].userid + 2),10);
  snprintf(this->mSzBuffer,0x6000,
           "inSert into auction_main(auction_id,occ_time,expire_time,owner_id,owner_name,buyer_id,buyer_name,price,instant_price,seal_flag,item_id,add_info,upgrade,seal_cnt,endurance,extend_info,amplify_option,amplify_value,owner_type,item_guid,unit_price,black_point,random_option,roi_high_key, roi_low_key, owner_nexon_id,seperate_upgrade) values(%llu,from_unixtime(%d),%d,%d,\'%s\',%d,\'%s\',%d,%d,%d,%u,%d,%hhu,%hhu,%hu,%u,%hhu,%hu,%hhu,\'%s\',%d,%d,0x%s,%lld,%d,\'%s\',%hhu)"
           ,local_28[1].dbId,local_28[1].dbtrId,local_28[1].userid - local_24,local_28[1].userid,
           *(undefined4 *)&local_28[1].mbWillDelete,local_46,local_28[2].userid,local_60,
           local_28[3].dbtrId,local_28[3].userid,(uint)local_28[3].mbWillDelete,
           local_28[3].mOwnerWorkId,*(undefined4 *)((int)&local_28[3].sLength + 1),
           (uint)((byte)local_28[3].sLength & 0x1f),(uint)(byte)((byte)local_28[3].sLength >> 5),
           (uint)*(ushort *)((int)&local_28[4].dbId + 1),*(undefined4 *)((int)&local_28[4].dbId + 3)
           ,(uint)*(byte *)((int)&local_28[4].dbtrId + 3),(uint)(ushort)local_28[4].userid,
           (uint)*(byte *)((int)&local_28[6].dbId + 2),pcVar11,uVar6,uVar5,&local_7d,uVar3,uVar4,
           uVar2,(undefined1 *)((int)&pDVar7->dbId + 2),(uint)bVar8);
  pTVar9 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar9,6,"%s",this->mSzBuffer);
  nsl::DBConnection::set_query(local_2c,"%s",this->mSzBuffer);
  local_20 = nsl::DBConnection::exec(local_2c,true);
  pTVar9 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar9,6,"out onAUCTION_DB_REGIST_ITEM");
  return local_20;
}

// Address: 0x80700da
// Name: HandlerFor_DB_::onAUCTION_DB_UPPER_BIDDING
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:980
// Evidence: ev_785fae41da983af99e8efb1ad3900f3f755f65d4db40f7839add7a757b3e99f6
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_UPPER_BIDDING(HandlerFor_DB_ * this, CMsgCell *
   pCell) */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_UPPER_BIDDING(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  TraceLog *pTVar1;
  DBConnection *this_00;
  LPDBTR_HEADER pDVar2;
  DWORD DVar3;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_UPPER_BIDDING pContext@[???]
                       Unresolved local var: int ret@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"In  onAUCTION_DB_UPPER_BIDDING");
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  pDVar2 = nsl::CMsgCell::GetDBTr(pCell);
  snprintf(this->mSzBuffer,0x6000,
           "upDate auction_main set buyer_id=%d,buyer_name=\'%s\',price=%d where auction_id=%llu",
           pDVar2[1].userid,&pDVar2[1].mbWillDelete,pDVar2[2].dbtrId,pDVar2[1].dbId,pDVar2[1].dbtrId
          );
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"%s",this->mSzBuffer);
  nsl::DBConnection::set_query(this_00,"%s",this->mSzBuffer);
  DVar3 = nsl::DBConnection::exec(this_00,true);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"out onAUCTION_DB_UPPER_BIDDING");
  return DVar3;
}

// Address: 0x8070202
// Name: HandlerFor_DB_::onAUCTION_DB_INSERT_AVERAGE_PRICE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1003
// Evidence: ev_6b400490d7d09bd7ab1daa907b1a69db643eaad85f68a14d09fa4d8ebe6c4adb
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_INSERT_AVERAGE_PRICE(HandlerFor_DB_ * this, CMsgCell
   * pCell) */

DWORD __thiscall
HandlerFor_DB_::onAUCTION_DB_INSERT_AVERAGE_PRICE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  bool bVar1;
  TraceLog *pTVar2;
  DBConnection *this_00;
  LPDBTR_HEADER pDVar3;
  DWORD DVar4;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_INSERT_AVERAGE_PRICE pContext@[???]
                       Unresolved local var: int ret@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"In  onAUCTION_DB_INSERT_AVERAGE_PRICE");
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  pDVar3 = nsl::CMsgCell::GetDBTr(pCell);
  bVar1 = ROI_Category::isEmpty((ROI_Category *)&pDVar3[1].mOwnerWorkId);
  if (bVar1) {
    nsl::DBConnection::set_query
              (this_00,
               "inSert into auction_average_price(item_id,upgrade,average_price,seperate_upgrade) values(%u,%hhu,%d,%hhu)"
               ,pDVar3[1].dbId,(uint)(byte)pDVar3[1].dbtrId,
               *(undefined4 *)((int)&pDVar3[1].dbtrId + 1),(uint)pDVar3[2].mbWillDelete);
  }
  else {
    nsl::DBConnection::set_query
              (this_00,
               "inSert into auction_roi_average_price(item_id,upgrade,average_price,roi_high_key,roi_low_key,roi_index1,roi_index2,roi_index3,real_purchase_count,seperate_upgrade) values(%u,%hhu,%d,%llu,%d,%d,%d,%d,1,%hhd)"
               ,pDVar3[1].dbId,(uint)(byte)pDVar3[1].dbtrId,
               *(undefined4 *)((int)&pDVar3[1].dbtrId + 1),pDVar3[1].mOwnerWorkId,pDVar3[1].sLength,
               pDVar3[2].dbId,(int)(short)pDVar3[2].dbtrId,
               (int)*(short *)((int)&pDVar3[2].dbtrId + 2),(int)(short)pDVar3[2].userid,
               (uint)pDVar3[2].mbWillDelete);
  }
  DVar4 = nsl::DBConnection::exec(this_00,true);
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"out onAUCTION_DB_INSERT_AVERAGE_PRICE");
  return DVar4;
}

// Address: 0x807038a
// Name: HandlerFor_DB_::onAUCTION_DB_GET_AVERAGE_PRICE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1084
// Evidence: ev_7e36d72c589501b548d5b1177a74661a42f8cf8ac5365ad635feacb2747f3bba
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_GET_AVERAGE_PRICE(HandlerFor_DB_ * this, CMsgCell *
   pCell) */

DWORD __thiscall
HandlerFor_DB_::onAUCTION_DB_GET_AVERAGE_PRICE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  int iVar1;
  uchar itemRefineValue;
  bool bVar2;
  TraceLog *pTVar3;
  int iVar4;
  Auction *this_00;
  ulong uVar5;
  ulonglong uVar6;
  ROI_AverageKey local_4c;
  uchar local_31;
  DBConnection *local_30;
  LPDBTR_HEADER local_2c;
  uint local_28;
  char local_21;
  uint local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_GET_AVERAGE_PRICE pContext@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: bool bRet@[???] */
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,6,"In  onAUCTION_DB_GET_AVERAGE_PRICE");
  local_30 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  nsl::DBConnection::set_query
            (local_30,
             "upDate auction_average_price as A, auction_manual_average_price as B SET A.average_price = B.average_price where A.item_id = B.item_id and A.upgrade = B.upgrade and B.is_apply = 0"
            );
  iVar4 = nsl::DBConnection::exec(local_30,true);
  if (iVar4 != 0) {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar3,7,"out onAUCTION_DB_GET_AVERAGE_PRICE(auction_manual_average_price), ERROR");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  uVar6 = nsl::DBConnection::getAffectedRowCount(local_30);
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"auction average price is updated manually(%d updated)",uVar6);
  nsl::DBConnection::set_query
            (local_30,"upDate auction_manual_average_price set is_apply = 1 where is_apply = 0");
  iVar4 = nsl::DBConnection::exec(local_30,true);
  if (iVar4 != 0) {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar3,7,
               "out onAUCTION_DB_GET_AVERAGE_PRICE(auction_manual_average_price is_apply), ERROR",
               uVar6);
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  uVar6 = nsl::DBConnection::getAffectedRowCount(local_30);
  pTVar3 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar3,5,"auction_manual_average_price disabled(%d rows)",uVar6);
  local_2c = nsl::CMsgCell::GetDBTr(pCell);
  nsl::DBConnection::set_query
            (local_30,
             "seLect item_id, upgrade, average_price, seperate_upgrade from auction_average_price");
  local_28 = nsl::DBConnection::exec(local_30,true);
  local_21 = '\x01';
  if (local_28 != 0) {
    pTVar3 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar3,7,"out onAUCTION_DB_GET_AVERAGE_PRICE, ERROR");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
                    /* Unresolved local var: uint row@[???] */
  local_20 = 0;
  local_28 = 0;
  do {
    uVar5 = nsl::DBConnection::get_n_rows(local_30);
    if (uVar5 <= local_20) {
LAB_080706ea:
      if (local_21 == '\x01') {
        pTVar3 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog(pTVar3,6,"out onAUCTION_DB_GET_AVERAGE_PRICE");
        return 0;
      }
      pTVar3 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar3,7,"Fail to fatch(). process exits.");
      puts("***************Fail to fatch(). process exits.************");
                    /* WARNING: Subroutine does not return */
      exit(2);
    }
                    /* Unresolved local var: uchar refine@[???]
                       Unresolved local var: ROI_AverageKey _temp_roi_average@[???] */
    local_21 = nsl::DBConnection::fetch(local_30);
    if (!(bool)local_21) {
      pTVar3 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar3,7,"ERROR, db->fetch()");
      goto LAB_080706ea;
    }
    bVar2 = nsl::DBConnection::get_ulong(local_30,0,(ulong *)(local_2c + 1));
    local_28 = (uint)bVar2;
    if (local_28 == 0) {
      local_28 = 0;
      goto LAB_080706ea;
    }
    bVar2 = nsl::DBConnection::get_ubyte(local_30,1,(uchar *)&local_2c[1].dbtrId);
    local_28 = (uint)bVar2;
    if (local_28 == 0) {
      local_28 = 0;
      goto LAB_080706ea;
    }
    bVar2 = nsl::DBConnection::get_int(local_30,2,(int *)((int)&local_2c[1].dbtrId + 1));
    local_28 = (uint)bVar2;
    if (local_28 == 0) {
      local_28 = 0;
      goto LAB_080706ea;
    }
    local_31 = '\0';
    bVar2 = nsl::DBConnection::get_ubyte(local_30,3,&local_31);
    local_28 = (uint)bVar2;
    if (local_28 == 0) goto LAB_080706ea;
    ROI_AverageKey::ROI_AverageKey(&local_4c);
    itemRefineValue = local_31;
    iVar4 = *(int *)((int)&local_2c[1].dbtrId + 1);
    iVar1 = local_2c[1].dbtrId;
    uVar5 = local_2c[1].dbId;
    this_00 = G_Auction();
    Auction::AddItemAveragePrice(this_00,uVar5,(uchar)iVar1,iVar4,0,&local_4c,itemRefineValue,true);
    local_20 = local_20 + 1;
  } while( true );
}

// Address: 0x8070754
// Name: HandlerFor_DB_::onAUCTION_DB_GET_ROI_AVERAGE_PRICE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1198
// Evidence: ev_c5613a9a4e6972b858741255e229d8735ec2daf91a99dd0180fcd5e66873c38f
/* WARNING: Type propagation algorithm not settling */
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_GET_ROI_AVERAGE_PRICE(HandlerFor_DB_ * this,
   CMsgCell * pCell) */

DWORD __thiscall
HandlerFor_DB_::onAUCTION_DB_GET_ROI_AVERAGE_PRICE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  int iVar1;
  int iVar2;
  uchar itemRefineValue;
  uint real_pur_cnt;
  bool bVar3;
  TraceLog *pTVar4;
  ulong uVar5;
  Auction *pAVar6;
  uchar local_69;
  uint local_68;
  ROI_AverageKey local_64;
  ROI_Average_Constraint local_4c;
  DBConnection *local_34;
  LPDBTR_HEADER local_30;
  uint local_2c;
  char local_25;
  uint local_24;
  int local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_GET_AVERAGE_PRICE pContext@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: bool bRet@[???]
                       Unresolved local var: ROI_Average_Constraint _roi_average_constraint@[???]
                       Unresolved local var: ROI_AverageKey _temp_roi_average_key@[???]
                       Unresolved local var: uint _purchase_cnt@[???] */
  pTVar4 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar4,6,"In  onAUCTION_DB_GET_ROI_AVERAGE_PRICE");
  local_34 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_30 = nsl::CMsgCell::GetDBTr(pCell);
  nsl::DBConnection::set_query
            (local_34,
             "seLect db_inf_max_price,db_inf_min_price,db_inf_prob,db_inf_limit_count,db_inf_base_mul_min_a,db_inf_base_mul_max_b from auction_roi_constraint"
            );
  local_2c = nsl::DBConnection::exec(local_34,true);
  local_25 = 1;
  if (local_2c != 0) {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"out onAUCTION_DB_GET_ROI_AVERAGE_PRICE roi_constraint, ERROR");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  ROI_Average_Constraint::ROI_Average_Constraint(&local_4c);
  uVar5 = nsl::DBConnection::get_n_rows(local_34);
  if (uVar5 == 1) {
    bVar3 = nsl::DBConnection::fetch(local_34);
    if (!bVar3) {
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar4,7,"out onAUCTION_DB_GET_ROI_AVERAGE_PRICE roi_constraint, ERROR db->fetch()"
                );
                    /* WARNING: Subroutine does not return */
      exit(1);
    }
    bVar3 = nsl::DBConnection::get_int(local_34,0,&local_4c.inf_max_price);
    if (!bVar3) {
      return 1;
    }
    bVar3 = nsl::DBConnection::get_int(local_34,1,&local_4c.inf_min_price);
    if (!bVar3) {
      return 1;
    }
    bVar3 = nsl::DBConnection::get_int(local_34,2,&local_4c.inf_prob);
    if (!bVar3) {
      return 1;
    }
    bVar3 = nsl::DBConnection::get_int(local_34,3,&local_4c.inf_limit_count);
    if (!bVar3) {
      return 1;
    }
    bVar3 = nsl::DBConnection::get_int(local_34,4,&local_4c.inf_base_mul_min_a);
    if (!bVar3) {
      return 1;
    }
    bVar3 = nsl::DBConnection::get_int(local_34,5,&local_4c.inf_base_mul_max_b);
    if (!bVar3) {
      return 1;
    }
  }
  pAVar6 = G_Auction();
  Auction::Set_ROI_Constraint(pAVar6,&local_4c);
  nsl::DBConnection::set_query
            (local_34,
             "seLect item_id,upgrade,roi_high_key,roi_low_key,roi_index1,roi_index2,roi_index3,average_price,real_purchase_count,seperate_upgrade from auction_roi_average_price"
            );
  local_2c = nsl::DBConnection::exec(local_34,true);
  local_25 = '\x01';
  if (local_2c != 0) {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar4,7,"out onAUCTION_DB_GET_ROI_AVERAGE_PRICE, ERROR");
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  ROI_AverageKey::ROI_AverageKey(&local_64);
  local_68 = 0;
                    /* Unresolved local var: uint row@[???] */
  local_24 = 0;
  do {
    uVar5 = nsl::DBConnection::get_n_rows(local_34);
    if (uVar5 <= local_24) {
LAB_08070cf4:
      if (local_25 == '\x01') {
        pTVar4 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog(pTVar4,6,"out onAUCTION_DB_GET_ROI_AVERAGE_PRICE");
        return 0;
      }
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,7,"Fail to fatch(). process exits.");
      puts("***************Fail to fatch(). process exits.************");
                    /* WARNING: Subroutine does not return */
      exit(2);
    }
                    /* Unresolved local var: int it@[???]
                       Unresolved local var: uchar refine@[???] */
    local_25 = nsl::DBConnection::fetch(local_34);
    if (!(bool)local_25) {
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar4,7,"ERROR, db->fetch()");
      goto LAB_08070cf4;
    }
    local_20 = 1;
    bVar3 = nsl::DBConnection::get_ulong(local_34,0,(ulong *)(local_30 + 1));
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_ubyte(local_34,iVar1,(uchar *)&local_30[1].dbtrId);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_longlong(local_34,iVar1,(longlong *)&local_64.option_category);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_int
                      (local_34,iVar1,&local_64.option_category.field_1._low_category_key);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_short(local_34,iVar1,(short *)&local_64.field_2.option_index_key)
    ;
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_short
                      (local_34,iVar1,local_64.field_2._oiv.option_index_value + 1);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_short
                      (local_34,iVar1,local_64.field_2._oiv.option_index_value + 2);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_int(local_34,iVar1,(int *)((int)&local_30[1].dbtrId + 1));
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_uint(local_34,iVar1,&local_68);
    iVar1 = local_20;
    local_2c = (uint)bVar3;
    if (local_2c == 0) {
      local_2c = 0;
      goto LAB_08070cf4;
    }
    local_69 = '\0';
    local_20 = local_20 + 1;
    bVar3 = nsl::DBConnection::get_ubyte(local_34,iVar1,&local_69);
    real_pur_cnt = local_68;
    itemRefineValue = local_69;
    local_2c = (uint)bVar3;
    if (local_2c == 0) goto LAB_08070cf4;
    local_64.baseItem_index = local_30[1].dbId;
    iVar1 = *(int *)((int)&local_30[1].dbtrId + 1);
    iVar2 = local_30[1].dbtrId;
    uVar5 = local_30[1].dbId;
    pAVar6 = G_Auction();
    Auction::AddItemAveragePrice
              (pAVar6,uVar5,(uchar)iVar2,iVar1,real_pur_cnt,&local_64,itemRefineValue,true);
    local_24 = local_24 + 1;
  } while( true );
}

// Address: 0x8070d62
// Name: HandlerFor_DB_::onAUCTION_DB_UPDATE_AVERAGE_PRICE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1327
// Evidence: ev_a4c230c12aea9e9ba89b29342b651b92101cdc3925dcc1cb20b56dcd3b4ad0cf
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_UPDATE_AVERAGE_PRICE(HandlerFor_DB_ * this, CMsgCell
   * pCell) */

DWORD __thiscall
HandlerFor_DB_::onAUCTION_DB_UPDATE_AVERAGE_PRICE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  bool bVar1;
  TraceLog *pTVar2;
  DBConnection *this_00;
  LPDBTR_HEADER pDVar3;
  DWORD DVar4;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_UPDATE_AVERAGE_PRICE pContext@[???]
                       Unresolved local var: int ret@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"In  onAUCTION_DB_UPDATE_AVERAGE_PRICE");
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  pDVar3 = nsl::CMsgCell::GetDBTr(pCell);
  bVar1 = ROI_Category::isEmpty((ROI_Category *)&pDVar3[1].mOwnerWorkId);
  if (bVar1) {
    nsl::DBConnection::set_query
              (this_00,
               "upDate auction_average_price set average_price=%d where item_id=%u and upgrade=%hhu and seperate_upgrade=%hhu"
               ,*(undefined4 *)((int)&pDVar3[1].dbtrId + 1),pDVar3[1].dbId,
               (uint)(byte)pDVar3[1].dbtrId,(uint)*(byte *)((int)&pDVar3[2].mOwnerWorkId + 3));
  }
  else {
    nsl::DBConnection::set_query
              (this_00,
               "upDate auction_roi_average_price set average_price=%d, real_purchase_count=%d where item_id=%u and upgrade=%hhu and roi_high_key=%lld and roi_low_key=%d and roi_index1=%d and roi_index2=%d and roi_index3=%d and seperate_upgrade=%hhu"
               ,*(undefined4 *)((int)&pDVar3[1].dbtrId + 1),*(undefined4 *)&pDVar3[2].mbWillDelete,
               pDVar3[1].dbId,(uint)(byte)pDVar3[1].dbtrId,pDVar3[1].mOwnerWorkId,pDVar3[1].sLength,
               pDVar3[2].dbId,(int)(short)pDVar3[2].dbtrId,
               (int)*(short *)((int)&pDVar3[2].dbtrId + 2),(int)(short)pDVar3[2].userid,
               (uint)*(byte *)((int)&pDVar3[2].mOwnerWorkId + 3));
  }
  DVar4 = nsl::DBConnection::exec(this_00,true);
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"out onAUCTION_DB_UPDATE_AVERAGE_PRICE");
  return DVar4;
}

// Address: 0x8070efa
// Name: HandlerFor_DB_::onAUCTION_DB_DELETE_ITEM
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1395
// Evidence: ev_89f74180550e406ed0314a8b46ee2309ce85bb09f1115e95592fd92edfe5de16
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_DELETE_ITEM(HandlerFor_DB_ * this, CMsgCell * pCell)
    */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_DELETE_ITEM(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  TraceLog *pTVar1;
  DBConnection *this_00;
  LPDBTR_HEADER pDVar2;
  DWORD DVar3;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_DELETE_ITEM pContext@[???]
                       Unresolved local var: int ret@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"In  onAUCTION_DB_DELETE_ITEM");
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  pDVar2 = nsl::CMsgCell::GetDBTr(pCell);
  snprintf(this->mSzBuffer,0x6000,"deLete from auction_main where auction_id = %llu",pDVar2[1].dbId,
           pDVar2[1].dbtrId);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"%s",this->mSzBuffer);
  nsl::DBConnection::set_query(this_00,"%s",this->mSzBuffer);
  DVar3 = nsl::DBConnection::exec(this_00,true);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"Out  onAUCTION_DB_DELETE_ITEM");
  return DVar3;
}

// Address: 0x8071000
// Name: HandlerFor_DB_::insertPackage
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1420
// Evidence: ev_d8cc667ab84eb6b3f76aa8374f39e33becc2f246d2afc39010aa44f21c8e6fe5
/* DWARF original prototype: DWORD insertPackage(HandlerFor_DB_ * this, DBConnection * db, int
   charac_no, int send_charac_no, char * send_charac_name, char * letter_text, uint * letter_id,
   time_t insertTime) */

DWORD __thiscall
HandlerFor_DB_::insertPackage
          (HandlerFor_DB_ *this,DBConnection *db,int charac_no,int send_charac_no,
          char *send_charac_name,char *letter_text,uint *letter_id,time_t insertTime)

{
  char *pcVar1;
  TraceLog *this_00;
  char *pcVar2;
  uint uVar3;
  uint uVar4;
  bool bVar5;
  char local_23a [538];
  DWORD local_20;
  
                    /* Unresolved local var: char[511] letter_text_ex@[???]
                       Unresolved local var: char[27] send_charac_name_ex@[???]
                       Unresolved local var: int ret@[???] */
  pcVar2 = local_23a;
  uVar3 = 0x1ff;
  bVar5 = ((uint)pcVar2 & 2) != 0;
  if (bVar5) {
    local_23a[0] = '\0';
    local_23a[1] = '\0';
    pcVar2 = local_23a + 2;
    uVar3 = 0x1fd;
  }
  for (uVar3 = uVar3 >> 2; uVar3 != 0; uVar3 = uVar3 - 1) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2[2] = '\0';
    pcVar2[3] = '\0';
    pcVar2 = pcVar2 + 4;
  }
  if (!bVar5) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2 = pcVar2 + 2;
  }
  *pcVar2 = '\0';
  nsl::DBConnection::escape_string(db,local_23a,letter_text);
  pcVar2 = local_23a + 0x1ff;
  uVar3 = 0x1b;
  bVar5 = ((uint)pcVar2 & 1) != 0;
  if (bVar5) {
    local_23a[0x1ff] = 0;
    pcVar2 = local_23a + 0x200;
    uVar3 = 0x1a;
  }
  if (((uint)pcVar2 & 2) != 0) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2 = pcVar2 + 2;
    uVar3 = uVar3 - 2;
  }
  uVar4 = 0;
  do {
    pcVar1 = pcVar2 + uVar4;
    pcVar1[0] = '\0';
    pcVar1[1] = '\0';
    pcVar1[2] = '\0';
    pcVar1[3] = '\0';
    uVar4 = uVar4 + 4;
  } while (uVar4 < (uVar3 & 0xfffffffc));
  pcVar2 = pcVar2 + uVar4;
  if ((uVar3 & 2) != 0) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2 = pcVar2 + 2;
  }
  if (!bVar5) {
    *pcVar2 = '\0';
  }
  nsl::DBConnection::escape_string(db,local_23a + 0x1ff,send_charac_name);
  snprintf(this->mSzBuffer,0x6000,
           "inSert into letter(charac_no,send_charac_no,send_charac_name,letter_text,reg_date,stat) values(%d,%d,\'%s\',\'%s\',from_unixtime(%d),%d)"
           ,charac_no,send_charac_no,local_23a + 0x1ff,local_23a,insertTime,1);
  this_00 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(this_00,6,"%s",this->mSzBuffer);
  nsl::DBConnection::set_query(db,this->mSzBuffer);
  local_20 = nsl::DBConnection::exec(db,true);
  if (local_20 == 0) {
    *letter_id = 0;
    nsl::DBConnection::set_query(db,"seLect @@identity");
    local_20 = nsl::DBConnection::exec(db,true);
    if (local_20 == 0) {
      bVar5 = nsl::DBConnection::fetch(db);
      if (bVar5) {
        bVar5 = nsl::DBConnection::get_uint(db,0,letter_id);
        if (!bVar5) {
          *letter_id = 0;
          local_20 = 2;
        }
      }
      else {
        local_20 = 2;
      }
    }
  }
  return local_20;
}

// Address: 0x8071230
// Name: HandlerFor_DB_::insertPackageData
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1484
// Evidence: ev_cd9eec671657b082d151f1b5e207700f9ad89e3e17bfcddf6b910a0dfc9a869f
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD insertPackageData(HandlerFor_DB_ * this, DBConnection * db,
   LPDBTR_GAME_DB_SEND_PACKAGE sendPackageInfo, uint * postal_id, int mailType) */

DWORD __thiscall
HandlerFor_DB_::insertPackageData
          (HandlerFor_DB_ *this,DBConnection *db,LPDBTR_GAME_DB_SEND_PACKAGE sendPackageInfo,
          uint *postal_id,int mailType)

{
  bool bVar1;
  byte bVar2;
  Auction *pAVar3;
  STItemInfo *pSVar4;
  TraceLog *pTVar5;
  PAY_TYPE PVar6;
  char *pcVar7;
  uint uVar8;
  char *pcVar9;
  uint uVar10;
  uint uVar11;
  uint uVar12;
  uint uVar13;
  uint uVar14;
  uint uVar15;
  int iVar16;
  uint uVar17;
  uint uVar18;
  uint uVar19;
  uint uVar20;
  time_t tVar21;
  int iVar22;
  ulong uVar23;
  char *pcVar24;
  uint uVar25;
  ulong uVar26;
  char local_a8 [87];
  char local_51;
  char local_50 [28];
  uint local_34;
  time_t local_30;
  tm *local_2c;
  byte local_27;
  byte local_26;
  byte local_25;
  DWORD local_24;
  uint local_20;
  
  bVar2 = 0;
                    /* Unresolved local var: long nInsertTime@[???]
                       Unresolved local var: tm * tmCurTime@[???]
                       Unresolved local var: bool isUnlimit@[???]
                       Unresolved local var: bool isAvatar@[???]
                       Unresolved local var: bool isCreature@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: uint letter_id@[???]
                       Unresolved local var: char[87] strSenderName@[???]
                       Unresolved local var: char[29] randomOption@[???] */
  time(&local_30);
  local_2c = localtime(&local_30);
  local_2c->tm_hour = local_2c->tm_hour + 1;
  local_2c->tm_min = 0;
  local_2c->tm_sec = 0;
  local_30 = mktime(local_2c);
  local_27 = 1;
  local_26 = 0;
  local_25 = 0;
  if (sendPackageInfo->letter_text_length < 0x100) {
    sendPackageInfo->letter_text[sendPackageInfo->letter_text_length] = '\0';
  }
  else {
    sendPackageInfo->letter_text[0xff] = '\0';
  }
  if ((sendPackageInfo->item_info).item_id != 0) {
                    /* Unresolved local var: int check_category@[???] */
    uVar26 = (sendPackageInfo->item_info).item_id;
    pAVar3 = G_Auction();
    pSVar4 = Auction::GetItemInfo(pAVar3,uVar26);
    local_20 = (uint)pSVar4->category_;
    pAVar3 = G_Auction();
    bVar1 = Auction::IsAvatarCategory(pAVar3,local_20);
    if (bVar1) {
      local_26 = 1;
      local_25 = 0;
    }
    else if (((int)local_20 < 0x36b1) || (0x36b4 < (int)local_20)) {
      local_26 = 0;
      local_25 = 0;
    }
    else {
      local_26 = 0;
      local_25 = 1;
    }
    if (((local_26 != 0) && (sendPackageInfo->owner_id != sendPackageInfo->receiver)) &&
       (local_24 = changeAvatarOwner(this,db,(sendPackageInfo->item_info).add_info,
                                     sendPackageInfo->owner_id,sendPackageInfo->receiver),
       local_24 != 0)) {
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,7,"ERROR, HandlerFor_DB_::changeAvatarOwner()");
      return local_24;
    }
  }
  local_34 = 0;
  if (sendPackageInfo->letter_text_length != 0) {
    pAVar3 = G_Auction();
    PVar6 = Auction::GetPayType(pAVar3);
    if (PVar6 == PAY_TYPE_POINT) {
      local_24 = insertPackage(this,db,sendPackageInfo->receiver,0,SENDER_NAME_GOLD,
                               sendPackageInfo->letter_text,&local_34,local_30);
    }
    else {
      local_24 = insertPackage(this,db,sendPackageInfo->receiver,0,SENDER_NAME,
                               sendPackageInfo->letter_text,&local_34,local_30);
    }
    if (local_24 != 0) {
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,7,"ERROR, HandlerFor_DB_::insertPackage()");
    }
    if (((sendPackageInfo->item_info).item_id == 0) && (sendPackageInfo->money == 0)) {
      pTVar5 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar5,7,"ERROR, HandlerFor_DB_::insertPackage() no Item, no Money");
      return local_24;
    }
  }
  pcVar7 = local_a8;
  for (iVar16 = 0x15; iVar16 != 0; iVar16 = iVar16 + -1) {
    pcVar7[0] = '\0';
    pcVar7[1] = '\0';
    pcVar7[2] = '\0';
    pcVar7[3] = '\0';
    pcVar7 = pcVar7 + ((uint)bVar2 * -2 + 1) * 4;
  }
  pcVar7[0] = '\0';
  pcVar7[1] = '\0';
  pcVar7[2] = '\0';
  pAVar3 = G_Auction();
  PVar6 = Auction::GetPayType(pAVar3);
  if (PVar6 == PAY_TYPE_POINT) {
    nsl::DBConnection::escape_string(db,local_a8,SENDER_NAME_GOLD);
  }
  else {
    nsl::DBConnection::escape_string(db,local_a8,SENDER_NAME);
  }
  if (local_26 != 0) {
    (sendPackageInfo->item_info).field_2.uniItemAttr = '\0';
  }
  pcVar7 = &local_51;
  uVar17 = 0x1d;
  bVar1 = ((uint)pcVar7 & 1) != 0;
  if (bVar1) {
    local_51 = '\0';
    pcVar7 = local_50;
    uVar17 = 0x1c;
  }
  if (((uint)pcVar7 & 2) != 0) {
    pcVar7[0] = '\0';
    pcVar7[1] = '\0';
    pcVar7 = pcVar7 + 2;
    uVar17 = uVar17 - 2;
  }
  uVar18 = 0;
  do {
    pcVar24 = pcVar7 + uVar18;
    pcVar24[0] = '\0';
    pcVar24[1] = '\0';
    pcVar24[2] = '\0';
    pcVar24[3] = '\0';
    uVar18 = uVar18 + 4;
  } while (uVar18 < (uVar17 & 0xfffffffc));
  pcVar7 = pcVar7 + uVar18;
  if ((uVar17 & 2) != 0) {
    pcVar7[0] = '\0';
    pcVar7[1] = '\0';
    pcVar7 = pcVar7 + 2;
  }
  if (!bVar1) {
    *pcVar7 = '\0';
  }
  DNFFLib::Binary2Hex((uchar *)&(sendPackageInfo->item_info).random_option_,0xe,&local_51);
  bVar2 = UpgradeSeparateInfo::GetUpgradeSeparate(&(sendPackageInfo->item_info).separate_info);
  uVar8 = (uint)bVar2;
  pcVar9 = nsl::DBConnection::blob_to_str(db,0,&(sendPackageInfo->item_info).guid_,10);
  uVar10 = (uint)local_27;
  uVar26 = (sendPackageInfo->item_info).extendInfo;
  uVar11 = (uint)local_26;
  uVar20 = (uint)local_25;
  uVar17 = sendPackageInfo->money;
  uVar12 = (uint)(sendPackageInfo->item_info).abilityValue_;
  uVar13 = (uint)(sendPackageInfo->item_info).abilityType_;
  uVar14 = (uint)(sendPackageInfo->item_info).field_2.uniItemAttr;
  uVar15 = (uint)(sendPackageInfo->item_info).endurance;
  iVar16 = (sendPackageInfo->item_info).add_info;
  uVar23 = (sendPackageInfo->item_info).item_id;
  uVar19 = (uint)(sendPackageInfo->item_info).seal;
  uVar18 = sendPackageInfo->receiver;
  iVar22 = sendPackageInfo->owner_id;
  pcVar7 = &local_51;
  pcVar24 = local_a8;
  tVar21 = local_30;
  uVar25 = local_34;
  nsl::DBConnection::set_query
            (db,
             "inSert into postal(occ_time,send_charac_no,receive_charac_no,seal_flag,item_id,add_info,endurance,upgrade,amplify_option,amplify_value,gold,send_charac_name,creature_flag,avata_flag,letter_id,extend_info,unlimit_flag,item_guid,random_option,seperate_upgrade, type) values(from_unixtime(%d),%d,%d,%d,%u,%d,%d,%d,%d,%d,%d,\'%s\',%d,%d,%d,%d,%d,\'%s\',0x%s,%d,%d)"
             ,local_30,iVar22,uVar18,uVar19,uVar23,iVar16,uVar15,uVar14,uVar13,uVar12,uVar17,pcVar24
             ,uVar20,uVar11,local_34,uVar26,uVar10,pcVar9,pcVar7,uVar8,mailType);
  local_24 = nsl::DBConnection::exec(db,true);
  if (local_24 == 0) {
    *postal_id = 0;
    nsl::DBConnection::set_query
              (db,"seLect @@identity",tVar21,iVar22,uVar18,uVar19,uVar23,iVar16,uVar15,uVar14,uVar13
               ,uVar12,uVar17,pcVar24,uVar20,uVar11,uVar25,uVar26,uVar10,pcVar9,pcVar7,uVar8,
               mailType);
    local_24 = nsl::DBConnection::exec(db,true);
    if (local_24 == 0) {
      bVar1 = nsl::DBConnection::fetch(db);
      if (bVar1) {
        bVar1 = nsl::DBConnection::get_uint(db,0,postal_id);
        if (!bVar1) {
          *postal_id = 0;
          pTVar5 = nsl::G_TraceLog();
          nsl::TraceLog::sysLog
                    (pTVar5,7,"ERROR, HandlerFor_DB_::insertPackage(), get_uint(seLect @@identity)")
          ;
          local_24 = 2;
        }
      }
      else {
        pTVar5 = nsl::G_TraceLog();
        nsl::TraceLog::sysLog
                  (pTVar5,7,"ERROR, HandlerFor_DB_::insertPackage(), fetch(seLect @@identity)");
        local_24 = 2;
      }
    }
  }
  else {
    pTVar5 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar5,7,"ERROR, HandlerFor_DB_::insertPackage(), inSert into postal");
  }
  return local_24;
}

// Address: 0x807187e
// Name: HandlerFor_DB_::changeAvatarOwner
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1760
// Evidence: ev_020d92f89f74edd6e10ee01f98b89850ca493c6be27530e1bcc63ed82e33501a
/* DWARF original prototype: DWORD changeAvatarOwner(HandlerFor_DB_ * this, DBConnection * db, uint
   src_item_key, uint src_charac_no, uint trg_charac_no) */

DWORD __thiscall
HandlerFor_DB_::changeAvatarOwner
          (HandlerFor_DB_ *this,DBConnection *db,uint src_item_key,uint src_charac_no,
          uint trg_charac_no)

{
  DWORD DVar1;
  
  nsl::DBConnection::set_query
            (db,"upDate user_items set charac_no=%u,slot=%d where ui_id=%d && charac_no=%u",
             trg_charac_no,10,src_item_key,src_charac_no);
  DVar1 = nsl::DBConnection::exec(db,true);
  return DVar1;
}

// Address: 0x80718ca
// Name: HandlerFor_DB_::onGAME_DB_SEND_PACKAGE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1772
// Evidence: ev_3e545c43c6aa02a610a72a18435d0e84c49586adf6a087a7f0939eeaa01bdc57
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onGAME_DB_SEND_PACKAGE(HandlerFor_DB_ * this, CMsgCell * pCell)
    */

DWORD __thiscall HandlerFor_DB_::onGAME_DB_SEND_PACKAGE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  ulong itemId;
  uint characId;
  DnfItemInfo *pDVar1;
  TraceLog *pTVar2;
  Auction *this_00;
  DWORD DVar3;
  uint local_34;
  DBConnection *local_30;
  LPDBTR_GAME_DB_SEND_PACKAGE local_2c;
  DWORD local_28;
  DBConnection *local_24;
  char *local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_GAME_DB_SEND_PACKAGE pContext@[???]
                       Unresolved local var: uint postal_id@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: DBConnection * db_auction@[???]
                       Unresolved local var: char * yyyymm@[???] */
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"In  onGAME_DB_SEND_PACKAGE");
  local_30 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,0);
  local_2c = (LPDBTR_GAME_DB_SEND_PACKAGE)nsl::CMsgCell::GetDBTr(pCell);
  local_34 = 0;
  pTVar2 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar2,6,"In  onGAME_DB_SEND_PACKAGE, insertPackageData(owner)");
  local_28 = insertPackageData(this,local_30,local_2c,&local_34,4);
  pTVar2 = nsl::G_TraceLog();
  DVar3 = local_28;
  nsl::TraceLog::sysLog
            (pTVar2,6,"Out  onGAME_DB_SEND_PACKAGE, insertPackageData(owner) (%d)",local_28);
  if (local_28 == 0) {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,6,"In  onGAME_DB_SEND_PACKAGE, update_history(owner)",DVar3);
    local_24 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
    local_20 = GetYYYYMM(this);
    snprintf(this->mSzBuffer,0x6000,
             "upDate auction_history_buyer_%s set pre_buyer_postal_id=%d where auction_id=%llu and pre_price=%d"
             ,local_20,local_34,(int)local_2c->auction_id,
             *(undefined4 *)((int)&local_2c->auction_id + 4),local_2c->money);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,6,"%s",this->mSzBuffer);
    nsl::DBConnection::set_query(local_24,"%s",this->mSzBuffer);
    local_28 = nsl::DBConnection::exec(local_24,true);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar2,6,"Out  onGAME_DB_SEND_PACKAGE, update_history(owner) (%d)",local_28);
    pDVar1 = &local_2c->item_info;
    itemId = local_2c->temp_item_id;
    characId = local_2c->receiver;
    this_00 = G_Auction();
    Auction::SendMessageToMonitor(this_00,characId,'\0',itemId,&pDVar1->random_option_);
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,6,"Out  onGAME_DB_SEND_PACKAGE (%d)",local_28);
  }
  else {
    pTVar2 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar2,6,"Out  onGAME_DB_SEND_PACKAGE (%d)",local_28);
  }
  return local_28;
}

// Address: 0x8071b3a
// Name: HandlerFor_DB_::onGAME_DB_SEND_PACKAGE_BY_EXPIRE
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:1829
// Evidence: ev_e7536ece9e25ff15208883e743701b5595664b21f59024150996953da849d80c
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onGAME_DB_SEND_PACKAGE_BY_EXPIRE(HandlerFor_DB_ * this, CMsgCell
   * pCell) */

DWORD __thiscall
HandlerFor_DB_::onGAME_DB_SEND_PACKAGE_BY_EXPIRE(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  byte bVar1;
  int iVar2;
  undefined4 uVar3;
  ulong uVar4;
  uint uVar5;
  LPDBTR_HEADER pDVar6;
  TraceLog *pTVar7;
  Auction *pAVar8;
  DWORD DVar9;
  uint local_38;
  uint local_34;
  DBConnection *local_30;
  LPDBTR_HEADER local_2c;
  DWORD local_28;
  DBConnection *local_24;
  char *local_20;
  
                    /* Unresolved local var: DBConnection * db_game@[???]
                       Unresolved local var: LPDBTR_GAME_DB_SEND_PACKAGE_BY_EXPIRE pContext@[???]
                       Unresolved local var: uint owner_postal_id@[???]
                       Unresolved local var: uint buyer_postal_id@[???]
                       Unresolved local var: int ret@[???]
                       Unresolved local var: DBConnection * db_auction@[???]
                       Unresolved local var: char * yyyymm@[???] */
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar7,6,"In  onGAME_DB_SEND_PACKAGE_BY_EXPIRE");
  local_30 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,0);
  local_2c = nsl::CMsgCell::GetDBTr(pCell);
  local_34 = 0;
  local_38 = 0;
  if (*(char *)((int)&local_2c[1].dbId + 1) != '\0') {
    iVar2 = local_2c[0x13].mOwnerWorkId;
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,6,"In  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, insertPackageData(buyer:%d)",iVar2);
    local_28 = insertPackageData(this,local_30,
                                 (LPDBTR_GAME_DB_SEND_PACKAGE)((int)&local_2c[0x12].dbId + 1),
                                 &local_38,4);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, insertPackageData(buyer) (%d)",
               local_28);
    if (local_28 != 0) {
      pTVar7 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog(pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE (%d)",local_28);
      return local_28;
    }
  }
  uVar3 = *(undefined4 *)((int)&local_2c[2].userid + 2);
  pTVar7 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog
            (pTVar7,6,"In  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, insertPackageData(owner:%d)",uVar3);
  if (*(int *)((int)&local_2c[2].userid + 2) == -1) {
    local_28 = 0;
  }
  else {
    local_28 = insertPackageData(this,local_30,
                                 (LPDBTR_GAME_DB_SEND_PACKAGE)((int)&local_2c[1].dbId + 2),&local_34
                                 ,5);
  }
  pTVar7 = nsl::G_TraceLog();
  DVar9 = local_28;
  nsl::TraceLog::sysLog
            (pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, insertPackageData(owner) (%d)",
             local_28);
  if (local_28 == 0) {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,6,"In  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, update_history(owner)",DVar9);
    local_24 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
    local_20 = GetYYYYMM(this);
    snprintf(this->mSzBuffer,0x6000,
             "upDate auction_history_%s set owner_postal_id=%d,buyer_postal_id=%d where auction_id=%llu and owner_postal_id = 0 and buyer_postal_id = 0"
             ,local_20,local_34,local_38,*(undefined4 *)((int)&local_2c[2].dbId + 2),
             *(undefined4 *)((int)&local_2c[2].dbtrId + 2));
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,6,"%s",this->mSzBuffer);
    nsl::DBConnection::set_query(local_24,"%s",this->mSzBuffer);
    local_28 = nsl::DBConnection::exec(local_24,true);
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE, update_history(owner) (%d)",local_28
              );
    bVar1 = (byte)local_2c[1].dbId;
    if (bVar1 == 1) {
      pDVar6 = local_2c + 0x15;
      uVar4 = local_2c[0x22].sLength;
      uVar5 = local_2c[0x13].mOwnerWorkId;
      pAVar8 = G_Auction();
      Auction::SendMessageToMonitor(pAVar8,uVar5,'\x02',uVar4,(RandomOption *)&pDVar6->userid);
      if (*(int *)((int)&local_2c[2].userid + 2) != -1) {
        pDVar6 = local_2c + 0x15;
        uVar4 = *(ulong *)((int)&local_2c[0x11].sLength + 1);
        uVar5 = *(uint *)((int)&local_2c[2].mOwnerWorkId + 1);
        pAVar8 = G_Auction();
        Auction::SendMessageToMonitor(pAVar8,uVar5,'\x01',uVar4,(RandomOption *)&pDVar6->userid);
      }
    }
    else if (bVar1 < 2) {
      if (bVar1 == 0) {
        if (*(char *)((int)&local_2c[1].dbId + 1) == '\0') {
          if (*(int *)((int)&local_2c[2].userid + 2) != -1) {
            pDVar6 = local_2c + 4;
            uVar4 = *(ulong *)((int)&local_2c[0x11].sLength + 1);
            uVar5 = *(uint *)((int)&local_2c[2].mOwnerWorkId + 1);
            pAVar8 = G_Auction();
            Auction::SendMessageToMonitor
                      (pAVar8,uVar5,'\x03',uVar4,(RandomOption *)((int)&pDVar6->userid + 1));
          }
        }
        else {
          pDVar6 = local_2c + 0x15;
          uVar4 = local_2c[0x22].sLength;
          uVar5 = local_2c[0x13].mOwnerWorkId;
          pAVar8 = G_Auction();
          Auction::SendMessageToMonitor(pAVar8,uVar5,'\x02',uVar4,(RandomOption *)&pDVar6->userid);
          if (*(int *)((int)&local_2c[2].userid + 2) != -1) {
            pDVar6 = local_2c + 0x15;
            uVar4 = *(ulong *)((int)&local_2c[0x11].sLength + 1);
            uVar5 = *(uint *)((int)&local_2c[2].mOwnerWorkId + 1);
            pAVar8 = G_Auction();
            Auction::SendMessageToMonitor(pAVar8,uVar5,'\x01',uVar4,(RandomOption *)&pDVar6->userid)
            ;
          }
        }
      }
    }
    else if (bVar1 == 2) {
      if (*(char *)((int)&local_2c[1].dbId + 1) != '\0') {
        pDVar6 = local_2c + 4;
        uVar4 = local_2c[0x22].sLength;
        uVar5 = local_2c[0x13].mOwnerWorkId;
        pAVar8 = G_Auction();
        Auction::SendMessageToMonitor
                  (pAVar8,uVar5,'\x04',uVar4,(RandomOption *)((int)&pDVar6->userid + 1));
      }
      if (*(int *)((int)&local_2c[2].userid + 2) != -1) {
        pDVar6 = local_2c + 4;
        uVar4 = *(ulong *)((int)&local_2c[0x11].sLength + 1);
        uVar5 = *(uint *)((int)&local_2c[2].mOwnerWorkId + 1);
        pAVar8 = G_Auction();
        Auction::SendMessageToMonitor
                  (pAVar8,uVar5,'\x05',uVar4,(RandomOption *)((int)&pDVar6->userid + 1));
      }
    }
    else if (bVar1 == 3) {
      pDVar6 = local_2c + 0x15;
      uVar4 = local_2c[0x22].sLength;
      uVar5 = local_2c[0x13].mOwnerWorkId;
      pAVar8 = G_Auction();
      Auction::SendMessageToMonitor(pAVar8,uVar5,'\x02',uVar4,(RandomOption *)&pDVar6->userid);
      if (*(int *)((int)&local_2c[2].userid + 2) != -1) {
        pDVar6 = local_2c + 0x15;
        uVar4 = *(ulong *)((int)&local_2c[0x11].sLength + 1);
        uVar5 = *(uint *)((int)&local_2c[2].mOwnerWorkId + 1);
        pAVar8 = G_Auction();
        Auction::SendMessageToMonitor(pAVar8,uVar5,'\x01',uVar4,(RandomOption *)&pDVar6->userid);
      }
    }
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE (%d)",local_28);
  }
  else {
    pTVar7 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog(pTVar7,6,"Out  onGAME_DB_SEND_PACKAGE_BY_EXPIRE (%d)",local_28);
  }
  return local_28;
}

// Address: 0x8072110
// Name: HandlerFor_DB_::onAUCTION_DB_EXPIRE_HISTORY
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2029
// Evidence: ev_2f5663de9149a81ff769a212c1ec2199ed60f7f6f0b8f78406db65908c8ffc03
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_EXPIRE_HISTORY(HandlerFor_DB_ * this, CMsgCell *
   pCell) */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_EXPIRE_HISTORY(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  byte bVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  ushort uVar5;
  undefined4 uVar6;
  undefined4 uVar7;
  undefined4 uVar8;
  undefined4 uVar9;
  undefined4 uVar10;
  undefined4 uVar11;
  undefined4 uVar12;
  undefined4 uVar13;
  undefined4 uVar14;
  undefined4 uVar15;
  int iVar16;
  int iVar17;
  int iVar18;
  int iVar19;
  int iVar20;
  int iVar21;
  byte bVar22;
  TraceLog *pTVar23;
  Auction *pAVar24;
  char *pcVar25;
  char *pcVar26;
  uint uVar27;
  uint uVar28;
  int iVar29;
  bool bVar30;
  char local_4d;
  char local_4c [28];
  time_t local_30;
  DBConnection *local_2c;
  LPDBTR_HEADER local_28;
  int local_24;
  DWORD local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_EXPIRE_HISTORY pContext@[???]
                       Unresolved local var: long time_now@[???]
                       Unresolved local var: int expire_time@[???]
                       Unresolved local var: char[29] randomOption@[???]
                       Unresolved local var: int ret@[???] */
  pTVar23 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar23,6,"In  onAUCTION_DB_EXPIRE_HISTORY");
  local_2c = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_28 = nsl::CMsgCell::GetDBTr(pCell);
  time(&local_30);
  pAVar24 = G_Auction();
  local_24 = Auction::GetExpireTime(pAVar24);
  if (local_28[1].mOwnerWorkId == -1) {
    pAVar24 = G_Auction();
    local_24 = Auction::GetSystemAuctionExpireTime(pAVar24);
  }
  pcVar25 = &local_4d;
  uVar27 = 0x1d;
  bVar30 = ((uint)pcVar25 & 1) != 0;
  if (bVar30) {
    local_4d = '\0';
    pcVar25 = local_4c;
    uVar27 = 0x1c;
  }
  if (((uint)pcVar25 & 2) != 0) {
    pcVar25[0] = '\0';
    pcVar25[1] = '\0';
    pcVar25 = pcVar25 + 2;
    uVar27 = uVar27 - 2;
  }
  uVar28 = 0;
  do {
    pcVar26 = pcVar25 + uVar28;
    pcVar26[0] = '\0';
    pcVar26[1] = '\0';
    pcVar26[2] = '\0';
    pcVar26[3] = '\0';
    uVar28 = uVar28 + 4;
  } while (uVar28 < (uVar27 & 0xfffffffc));
  pcVar25 = pcVar25 + uVar28;
  if ((uVar27 & 2) != 0) {
    pcVar25[0] = '\0';
    pcVar25[1] = '\0';
    pcVar25 = pcVar25 + 2;
  }
  if (!bVar30) {
    *pcVar25 = '\0';
  }
  DNFFLib::Binary2Hex(&local_28[3].mbWillDelete,0xe,&local_4d);
  bVar22 = UpgradeSeparateInfo::GetUpgradeSeparate
                     ((UpgradeSeparateInfo *)((int)&local_28[4].dbtrId + 1));
  bVar1 = *(byte *)((int)&local_28[6].dbId + 1);
  uVar6 = *(undefined4 *)((int)&local_28[5].sLength + 1);
  uVar7 = *(undefined4 *)((int)&local_28[5].mOwnerWorkId + 1);
  uVar8 = *(undefined4 *)((int)&local_28[5].dbtrId + 2);
  uVar9 = *(undefined4 *)((int)&local_28[5].userid + 2);
  uVar10 = *(undefined4 *)((int)&local_28[5].dbId + 2);
  pcVar25 = nsl::DBConnection::blob_to_str(local_2c,0,(void *)((int)&local_28[3].dbId + 2),10);
  iVar20 = local_28[3].dbId;
  bVar2 = *(byte *)((int)&local_28[2].sLength + 3);
  uVar11 = *(undefined4 *)((int)&local_28[4].sLength + 2);
  uVar12 = *(undefined4 *)((int)&local_28[4].mOwnerWorkId + 2);
  uVar13 = *(undefined4 *)((int)&local_28[2].mOwnerWorkId + 3);
  uVar5 = *(ushort *)((int)&local_28[2].mOwnerWorkId + 1);
  bVar3 = *(byte *)((int)&local_28[2].userid + 1);
  bVar4 = *(byte *)((int)&local_28[2].userid + 1);
  uVar14 = *(undefined4 *)((int)&local_28[2].userid + 2);
  uVar15 = *(undefined4 *)((int)&local_28[2].dbtrId + 1);
  iVar21 = local_28[2].dbtrId;
  iVar16 = local_28[2].dbId;
  uVar27 = local_28[1].sLength;
  iVar17 = local_28[1].mOwnerWorkId;
  bVar30 = local_28[1].mbWillDelete;
  iVar29 = local_28[1].userid - local_24;
  iVar18 = local_28[1].dbId;
  iVar19 = local_28[1].dbtrId;
  pcVar26 = GetYYYYMM(this);
  nsl::DBConnection::set_query
            (local_2c,
             "inSert into auction_history_%s(auction_id,start_time,occ_time,event_type,owner_id,buyer_id,price,seal_flag,item_id,add_info,upgrade,seal_cnt,endurance,extend_info,owner_postal_id,buyer_postal_id,amplify_option,amplify_value,item_guid,unit_price,roi_high_key, roi_low_key, commission, owner_type,random_option,seperate_upgrade) values(%llu,from_unixtime(%d),from_unixtime(%d),%hhu,%d,%d,%d,%d,%u,%d,%hhu,%hhu,%hu,%hu,%u,%u,%hhu,%hu,\'%s\',%d,%llu, %d,%d,%d,0x%s,%d)"
             ,pcVar26,iVar18,iVar19,iVar29,local_30,(uint)bVar30,iVar17,uVar27,iVar16,
             (uint)(byte)iVar21,uVar15,uVar14,(uint)(bVar4 & 0x1f),(uint)(bVar3 >> 5),(uint)uVar5,
             uVar13,uVar12,uVar11,(uint)bVar2,(uint)(ushort)iVar20,pcVar25,uVar10,uVar8,uVar9,uVar7,
             uVar6,(uint)bVar1,&local_4d,(uint)bVar22);
  local_20 = nsl::DBConnection::exec(local_2c,true);
  pTVar23 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar23,6,"out onAUCTION_DB_EXPIRE_HISTORY");
  return local_20;
}

// Address: 0x80724cc
// Name: HandlerFor_DB_::onAUCTION_DB_BUYER_HISTORY
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2247
// Evidence: ev_a4178f9614aacb5aa0c9e41e6d37e0d113fe729666e0aac4b7f3eaa5e1e4c0c4
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_BUYER_HISTORY(HandlerFor_DB_ * this, CMsgCell *
   pCell) */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_BUYER_HISTORY(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  TraceLog *pTVar1;
  time_t local_30;
  DBConnection *local_2c;
  LPDBTR_HEADER local_28;
  char *local_24;
  DWORD local_20;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_BUYER_HISTORY pContext@[???]
                       Unresolved local var: long time_now@[???]
                       Unresolved local var: char * yyyymm@[???]
                       Unresolved local var: int ret@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"In  onAUCTION_DB_BUYER_HISTORY");
  local_2c = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  local_28 = nsl::CMsgCell::GetDBTr(pCell);
  time(&local_30);
  local_24 = GetYYYYMM(this);
  nsl::DBConnection::set_query
            (local_2c,
             "inSert into auction_history_buyer_%s(auction_id,occ_time,pre_buyer_id,buyer_id,pre_price,price,pre_buyer_postal_id) values(%llu,from_unixtime(%d),%d,%d,%d,%d,%u)"
             ,local_24,local_28[1].dbId,local_28[1].dbtrId,local_30,local_28[1].userid,
             *(undefined4 *)&local_28[1].mbWillDelete,
             *(undefined4 *)((int)&local_28[1].mOwnerWorkId + 3),
             *(undefined4 *)((int)&local_28[1].sLength + 3),
             *(undefined4 *)((int)&local_28[2].dbId + 3));
  local_20 = nsl::DBConnection::exec(local_2c,true);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"out onAUCTION_DB_BUYER_HISTORY");
  return local_20;
}

// Address: 0x80725e4
// Name: HandlerFor_DB_::onAUCTION_DB_PING
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2285
// Evidence: ev_6ad6188f478e5836deb482df07759625820ddc2fa115181966fcb3cb8d301f23
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_PING(HandlerFor_DB_ * this, CMsgCell * pCell) */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_PING(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  DBConnection *this_00;
  DWORD DVar1;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: int ret@[???] */
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  nsl::DBConnection::set_query(this_00,"select now()");
  DVar1 = nsl::DBConnection::exec(this_00,true);
  return DVar1;
}

// Address: 0x8072636
// Name: HandlerFor_DB_::onAUCTION_DB_UPDATE_ITEM
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2881
// Evidence: ev_b8932abd83d359458a931bd0cf5efb6e8f33bf04d66dfc1ec0ad689b162752c1
/* WARNING: Struct "ITimeEntity": ignoring overlapping field "bTerminated" */
/* DWARF original prototype: DWORD onAUCTION_DB_UPDATE_ITEM(HandlerFor_DB_ * this, CMsgCell * pCell)
    */

DWORD __thiscall HandlerFor_DB_::onAUCTION_DB_UPDATE_ITEM(HandlerFor_DB_ *this,CMsgCell *pCell)

{
  TraceLog *pTVar1;
  DBConnection *this_00;
  LPDBTR_HEADER pDVar2;
  DWORD DVar3;
  
                    /* Unresolved local var: DBConnection * db@[???]
                       Unresolved local var: LPDBTR_AUCTION_DB_UPDATE_ITEM pContext@[???]
                       Unresolved local var: int ret@[???] */
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"In  onAUCTION_DB_UPDATE_ITEM");
  this_00 = nsl::DBConnections::getDBConnection(&nsl::pApp->super_DBConnections,1);
  pDVar2 = nsl::CMsgCell::GetDBTr(pCell);
  snprintf(this->mSzBuffer,0x6000,
           "update auction_main set instant_price=%d,add_info=%d where auction_id = %llu",
           pDVar2[1].userid,*(undefined4 *)&pDVar2[1].mbWillDelete,pDVar2[1].dbId,pDVar2[1].dbtrId);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"%s",this->mSzBuffer);
  nsl::DBConnection::set_query(this_00,"%s",this->mSzBuffer);
  DVar3 = nsl::DBConnection::exec(this_00,true);
  pTVar1 = nsl::G_TraceLog();
  nsl::TraceLog::sysLog(pTVar1,6,"Out  onAUCTION_DB_UPDATE_ITEM");
  return DVar3;
}

// Address: 0x8072752
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2900
// Evidence: ev_7e273a7d63683f3cb6c1af6dbdf84686add4492e9790a5bb018fa022d0f0037f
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
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<Zone>::sync == '\0') {
      nsl::GlobalInstance<Zone>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Zone>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Zone>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x807288e
// Name: _GLOBAL__I__ZN14HandlerFor_DB_15DecryptPasswordEPKcPc
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/HandlerFor_DB_.cpp:2900
// Evidence: ev_41627c039e56109d931b10ff3402b249469f84b9a1b0befa25a7976486b15d65
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN14HandlerFor_DB_15DecryptPasswordEPKcPc(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

