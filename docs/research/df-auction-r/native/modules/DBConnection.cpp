/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a1c9c
// Name: nsl::DBConnection::DBConnection
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:19
// Evidence: ev_c0a8b4605eb5ec0d927c205260cfc26befbee800b2c48113d4f7b9ea842121b1
/* DWARF original prototype: void DBConnection(DBConnection * this) */

void __thiscall nsl::DBConnection::DBConnection(DBConnection *this)

{
  this->h_db = (MYSQL *)0x0;
  return;
}

// Address: 0x80a1caa
// Name: nsl::DBConnection::~DBConnection
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:24
// Evidence: ev_a0dc976849d4aa3754697fa51508c40f08ae9412102d8a4245358e3a2f80c105
/* DWARF original prototype: void ~DBConnection(DBConnection * this, int __in_chrg) */

void __thiscall nsl::DBConnection::~DBConnection(DBConnection *this,int __in_chrg)

{
  close(this);
  return;
}

// Address: 0x80a1cbe
// Name: nsl::DBConnection::init_db_handle
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:30
// Evidence: ev_2a838a1d88578542dbe109d7df536a0d4200fc1bc097f146def3e6e1f9fd738c
/* DWARF original prototype: bool init_db_handle(DBConnection * this) */

bool __thiscall nsl::DBConnection::init_db_handle(DBConnection *this)

{
  bool bVar1;
  TraceLog *pTVar2;
  MYSQL *pMVar3;
  
  if (this->h_db == (MYSQL *)0x0) {
    pMVar3 = (MYSQL *)mysql_init(0);
    this->h_db = pMVar3;
    if (this->h_db == (MYSQL *)0x0) {
      pTVar2 = G_TraceLog();
      TraceLog::sysLog(pTVar2,7,"Fail: Can\'t Alloc DB handle memory");
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
  }
  else {
    pTVar2 = G_TraceLog();
    TraceLog::sysLog(pTVar2,7,"Fail: init_db_handle");
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80a1d36
// Name: nsl::DBConnection::init
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:59
// Evidence: ev_47e2f18ba7302844cd2c014866c46d85d849ed9b04582ed2cafa3a22847bee17
/* DWARF original prototype: bool init(DBConnection * this) */

bool __thiscall nsl::DBConnection::init(DBConnection *this)

{
  bool bVar1;
  
                    /* Unresolved local var: bool ret@[???] */
  bVar1 = init_db_handle(this);
  if (bVar1) {
    bVar1 = set_compress_option(this);
    if (bVar1) {
      bVar1 = set_read_default_grp_option(this);
      if (bVar1) {
        memset(this->m_query,0,0x6001);
        this->m_query_len = 0;
        this->m_res = (MYSQL_RES *)0x0;
        this->m_len = (ulong *)0x0;
        this->m_num_rows = 0;
        this->m_num_fields = 0;
        bVar1 = true;
      }
      else {
        bVar1 = false;
      }
    }
    else {
      bVar1 = false;
    }
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x80a1dfa
// Name: nsl::DBConnection::close
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:92
// Evidence: ev_8d8c0052a790c7324d53a41470c4c6878ff5018e88951a82fb8d92a6ab6388be
/* DWARF original prototype: void close(DBConnection * this) */

void __thiscall nsl::DBConnection::close(DBConnection *this)

{
  if (this->h_db != (MYSQL *)0x0) {
    mysql_close(this->h_db);
    this->h_db = (MYSQL *)0x0;
  }
  return;
}

// Address: 0x80a1e22
// Name: nsl::DBConnection::open
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:106
// Evidence: ev_3c8e3ee4a5d1b08f4df17022ec1767bf5ce4d65a40a0b73450d3abbdaa61a679
/* DWARF original prototype: bool open(DBConnection * this, char * ip, char * dbname, char * id,
   char * pass, uint port) */

bool __thiscall
nsl::DBConnection::open(DBConnection *this,char *ip,char *dbname,char *id,char *pass,uint port)

{
  int iVar1;
  undefined4 uVar2;
  TraceLog *this_00;
  
  strncpy(this->dbIp_,ip,0x10);
  this->dbPort_ = port;
  strncpy(this->dbAcc_,id,0x14);
  strncpy(this->dbPwd_,pass,0x14);
  strncpy(this->dbName_,dbname,0x1e);
  iVar1 = mysql_real_connect(this->h_db,ip,id,pass,dbname,port,0,0);
  if (iVar1 != 0) {
    printf("%s %s SUCCESS\n",ip,dbname);
  }
  else {
    uVar2 = mysql_errno(this->h_db);
    this_00 = G_TraceLog();
    TraceLog::errorLog(this_00,"%s %u %s %s %s error=\'%d\' FAILED",ip,port,dbname,id,pass,uVar2);
    uVar2 = mysql_errno(this->h_db);
    printf("%s %u %s %s %s error=\'%d\' FAILED\n",ip,port,dbname,id,pass,uVar2);
  }
  return iVar1 != 0;
}

// Address: 0x80a1fba
// Name: nsl::DBConnection::set_query
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:138
// Evidence: ev_2ebc89d8ca6705afb601e80f6a2018cd8c5bcce4faa580ae8163669834e2fad2
/* DWARF original prototype: bool set_query(DBConnection * this, char * format, ...) */

bool __thiscall nsl::DBConnection::set_query(DBConnection *this,char *format,...)

{
  size_t sVar1;
  
                    /* Unresolved local var: va_list vl@[???]
                       Unresolved local var: int len@[???] */
  vsprintf(this->m_query,format,&stack0x0000000c);
  sVar1 = strlen(this->m_query);
  if ((int)sVar1 < 0x6000) {
    this->m_query_len = sVar1;
  }
  return (int)sVar1 < 0x6000;
}

// Address: 0x80a2016
// Name: nsl::DBConnection::exec
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:284
// Evidence: ev_0f3fef35df5eed414466f8791d8538229acd1fce46213bba24ff089ed345dd0b
/* DWARF original prototype: int exec(DBConnection * this, bool bLog) */

int __thiscall nsl::DBConnection::exec(DBConnection *this,bool bLog)

{
  MYSQL_RES *pMVar1;
  ulong uVar2;
  int iVar3;
  TraceLog *this_00;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: int iret@[???]
                       Unresolved local var: int i@[???] */
  for (local_10 = 0; local_10 < 5; local_10 = local_10 + 1) {
    local_14 = exec_query(this);
    if (local_14 == 1) {
      return 1;
    }
    if (local_14 == 0) break;
  }
  if (local_14 == 0) {
    pMVar1 = (MYSQL_RES *)mysql_store_result(this->h_db);
    this->m_res = pMVar1;
    if (this->m_res == (MYSQL_RES *)0x0) {
      this->m_num_rows = 0;
      this->m_num_fields = 0;
    }
    else {
      uVar2 = mysql_num_rows(this->m_res);
      this->m_num_rows = uVar2;
      uVar2 = mysql_num_fields(this->m_res);
      this->m_num_fields = uVar2;
    }
    iVar3 = 0;
  }
  else {
    if (bLog) {
      iVar3 = this->m_db_err;
      this_00 = G_TraceLog();
      TraceLog::sysLog(this_00,7,"Database query error. The last query(\'%s\') has been lost.(%d)",
                       this->m_query,iVar3);
    }
    iVar3 = 2;
  }
  return iVar3;
}

// Address: 0x80a2114
// Name: nsl::DBConnection::clear_result_set
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:336
// Evidence: ev_6ccde7ecf7a756735dde6500da7f51ea65770cdf0f98f0f62416098dd178398e
/* DWARF original prototype: void clear_result_set(DBConnection * this) */

void __thiscall nsl::DBConnection::clear_result_set(DBConnection *this)

{
  if (this->m_res != (MYSQL_RES *)0x0) {
    mysql_free_result(this->m_res);
  }
  this->m_res = (MYSQL_RES *)0x0;
  this->m_row = (MYSQL_ROW)0x0;
  return;
}

// Address: 0x80a2148
// Name: nsl::DBConnection::fetch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:352
// Evidence: ev_79282abb7d6e5c3c28d21ac94a70a32288a22542a8ee361b6fb6adeccb6de792
/* DWARF original prototype: bool fetch(DBConnection * this) */

bool __thiscall nsl::DBConnection::fetch(DBConnection *this)

{
  bool bVar1;
  MYSQL_ROW ppcVar2;
  ulong *puVar3;
  
  if (this->m_res == (MYSQL_RES *)0x0) {
    bVar1 = false;
  }
  else {
    ppcVar2 = (MYSQL_ROW)mysql_fetch_row(this->m_res);
    this->m_row = ppcVar2;
    if (this->m_row == (MYSQL_ROW)0x0) {
      bVar1 = false;
    }
    else {
      puVar3 = (ulong *)mysql_fetch_lengths(this->m_res);
      this->m_len = puVar3;
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x80a21a0
// Name: nsl::DBConnection::ping
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:368
// Evidence: ev_cb720b2c28038dcac6d334ddaf7795c7eae88cacaed0708776027a5a4d1fa9ad
/* DWARF original prototype: void ping(DBConnection * this) */

void __thiscall nsl::DBConnection::ping(DBConnection *this)

{
  mysql_ping(this->h_db);
  return;
}

// Address: 0x80a21b6
// Name: nsl::DBConnection::set_compress_option
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:373
// Evidence: ev_557844ca577615619a0c419c13ef26f09d780cebb18b2f713de97d3a6f6d043b
/* DWARF original prototype: bool set_compress_option(DBConnection * this) */

bool __thiscall nsl::DBConnection::set_compress_option(DBConnection *this)

{
  int iVar1;
  TraceLog *this_00;
  
  iVar1 = mysql_options(this->h_db,1,0);
  if (iVar1 != 0) {
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"Fail: set_compress_option");
  }
  return iVar1 == 0;
}

// Address: 0x80a220e
// Name: nsl::DBConnection::set_read_default_grp_option
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:396
// Evidence: ev_b807a0151c542b37eead4650c85eb1adeff9700d1412e6b9d560516fedd8b0d1
/* DWARF original prototype: bool set_read_default_grp_option(DBConnection * this) */

bool __thiscall nsl::DBConnection::set_read_default_grp_option(DBConnection *this)

{
  int iVar1;
  TraceLog *this_00;
  
  iVar1 = mysql_options(this->h_db,5,"UseSQL");
  if (iVar1 != 0) {
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"Fail: set_read_default_grp_option");
  }
  return iVar1 == 0;
}

// Address: 0x80a2266
// Name: nsl::DBConnection::set_charset_name_option
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:415
// Evidence: ev_a39016297535157be339038f42493775f264e0488ab3fd4d542169a70c63f03d
/* DWARF original prototype: bool set_charset_name_option(DBConnection * this) */

bool __thiscall nsl::DBConnection::set_charset_name_option(DBConnection *this)

{
  int iVar1;
  TraceLog *this_00;
  
  iVar1 = mysql_options(this->h_db,7,&DAT_0815effa);
  if (iVar1 != 0) {
    this_00 = G_TraceLog();
    TraceLog::sysLog(this_00,7,"Fail: Can\'t set mysql charset name option");
  }
  return iVar1 == 0;
}

// Address: 0x80a22be
// Name: nsl::DBConnection::set_reconnect_option
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:441
// Evidence: ev_97283a86b30296d287c7b576dcfe3967900a107568422bef133d158d79643e22
/* DWARF original prototype: bool set_reconnect_option(DBConnection * this) */

bool __thiscall nsl::DBConnection::set_reconnect_option(DBConnection *this)

{
  return true;
}

// Address: 0x80a22c8
// Name: nsl::DBConnection::escape_string
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:459
// Evidence: ev_993427a1cfc361f5822cf96398682902d8aa96852082dd527ef83fa688369b76
/* DWARF original prototype: ulong escape_string(DBConnection * this, char * to, char * from) */

ulong __thiscall nsl::DBConnection::escape_string(DBConnection *this,char *to,char *from)

{
  size_t sVar1;
  ulong uVar2;
  
  sVar1 = strlen(from);
  uVar2 = mysql_real_escape_string(this->h_db,to,from,sVar1);
  return uVar2;
}

// Address: 0x80a22fa
// Name: nsl::DBConnection::blob_to_str
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:465
// Evidence: ev_0def0749b9ad74c52751a442236cb028e85bba4d2faba5ba89795008feb69666
/* DWARF original prototype: char * blob_to_str(DBConnection * this, int idx, void * blob, int size)
    */

char * __thiscall nsl::DBConnection::blob_to_str(DBConnection *this,int idx,void *blob,int size)

{
  TraceLog *this_00;
  int iVar1;
  
                    /* Unresolved local var: char * p@[???] */
  if ((((idx < 0) || (9 < idx)) || (blob == (void *)0x0)) || (0x5fff < size)) {
    this_00 = G_TraceLog();
    TraceLog::errorLog(this_00,"set SESSION wait_timeout Error");
  }
  this->temp_buf[idx][0] = '\0';
  if (0 < size) {
    iVar1 = mysql_real_escape_string(this->h_db,this->temp_buf + idx,blob,size);
    this->temp_buf[idx][iVar1] = '\0';
  }
  return this->temp_buf[idx];
}

// Address: 0x80a23aa
// Name: nsl::DBConnection::getAffectedRowCount
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:490
// Evidence: ev_8ca3e2f3acc7e8a9cbd990f7bc4c4cd694c23d68db30ec2a6cb52b987e8d15e8
/* DWARF original prototype: ulonglong getAffectedRowCount(DBConnection * this) */

ulonglong __thiscall nsl::DBConnection::getAffectedRowCount(DBConnection *this)

{
  ulonglong uVar1;
  
  uVar1 = mysql_affected_rows(this->h_db);
  return uVar1;
}

// Address: 0x80a23bf
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:497
// Evidence: ev_fdbf754cb61f8ad8188c20332291b2903fe56f88ef43e8374ce645a2365775a9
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

// Address: 0x80a243c
// Name: _GLOBAL__I__ZN3nsl12DBConnectionC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:497
// Evidence: ev_a3d5aa9c38ef48e8b2aa026b867127c98bf0151b055d99c00c1c4b591ab8347e
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl12DBConnectionC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

// Address: 0x80a2458
// Name: nsl::DBConnection::exec_query
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/DBConnection.cpp:170
// Evidence: ev_6c878004fb7d2ca4018228f07b13840a211250fd338daf841a96f2c3dabde34e
/* DWARF original prototype: int exec_query(DBConnection * this) */

int __thiscall nsl::DBConnection::exec_query(DBConnection *this)

{
  uint uVar1;
  int iVar2;
  TraceLog *pTVar3;
  int iVar4;
  undefined4 uVar5;
  
                    /* Unresolved local var: int db_ret@[???] */
  clear_result_set(this);
  iVar2 = mysql_real_query(this->h_db,this->m_query,this->m_query_len);
  if (iVar2 == 0) {
    iVar2 = 0;
  }
  else {
    iVar2 = mysql_errno(this->h_db);
    this->m_db_err = iVar2;
    iVar2 = this->m_db_err;
    pTVar3 = G_TraceLog();
    TraceLog::sysLog(pTVar3,7,"Fail: mysql_real_query(), %d",iVar2);
    if ((((this->m_db_err == 0x7d5) || (this->m_db_err == 0x7dd)) || (this->m_db_err == 0x7d3)) ||
       (this->m_db_err == 0x7d6)) {
                    /* Unresolved local var: int db_ret@[???] */
      pTVar3 = G_TraceLog();
      TraceLog::sysLog(pTVar3,7,"Fail: DB connection lost, reconnecting...",iVar2);
      iVar2 = mysql_ping(this->h_db);
      if (iVar2 != 0) {
        iVar4 = mysql_errno(this->h_db);
        if (iVar4 == 0x7d6) {
          iVar4 = mysql_real_connect(this->h_db,this->dbIp_,this->dbAcc_,this->dbPwd_,this->dbName_,
                                     this->dbPort_,0,0);
          if (iVar4 == 0) {
            uVar5 = mysql_errno(this->h_db);
            pTVar3 = G_TraceLog();
            TraceLog::sysLog(pTVar3,7,"DB reconnection fail. err_no(%d)",uVar5);
          }
          else {
            pTVar3 = G_TraceLog();
            TraceLog::sysLog(pTVar3,7,"DB Reconnect By Server Gone Error");
          }
          uVar1 = this->dbPort_;
          uVar5 = mysql_errno(this->h_db);
          pTVar3 = G_TraceLog();
          TraceLog::sysLog(pTVar3,7,
                           "DB reconnection fail. %d, %d (dbname : %s, ip : %s, port : %d, id : %s, pwd : %s)"
                           ,iVar2,uVar5,this->dbName_,this->dbIp_,uVar1,this->dbAcc_,this->dbPwd_);
        }
        else {
          uVar5 = mysql_errno(this->h_db);
          pTVar3 = G_TraceLog();
          TraceLog::sysLog(pTVar3,7,"DB reconnection fail. %d, %d",iVar2,uVar5);
        }
      }
      iVar2 = 2;
    }
    else {
      if (this->m_db_err != 0x426) {
        uVar5 = mysql_errno(this->h_db);
        pTVar3 = G_TraceLog();
        TraceLog::sysLog(pTVar3,7,"DB error occured (%d) Query(\'%s\')",uVar5,this->m_query);
      }
      iVar2 = 1;
    }
  }
  return iVar2;
}

