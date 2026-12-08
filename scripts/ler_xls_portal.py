"""Leitor restrito aos relatórios BIFF8 exportados pelo portal; validações de conteúdo no importador."""
import struct as S, pathlib,collections
u16=lambda b,o=0:S.unpack_from('<H',b,o)[0]
u32=lambda b,o=0:S.unpack_from('<I',b,o)[0]
def cfb(path):
 b=pathlib.Path(path).read_bytes(); sec=1<<u16(b,30); mini=1<<u16(b,32); get=lambda i:b[(i+1)*sec:(i+2)*sec]; dif=list(S.unpack_from('<109I',b,76)); fat=[]
 for i in dif:
  if i<0xfffffffa:fat.extend(S.unpack('<%dI'%(sec//4),get(i)))
 def chain(i,table,read):
  a=[];seen=set()
  while i<0xfffffffa:
   if i in seen:raise ValueError('cycle')
   seen.add(i);a.append(read(i));i=table[i]
  return b''.join(a)
 directory=chain(u32(b,48),fat,get); entries={}
 for o in range(0,len(directory),128):
  r=directory[o:o+128];n=u16(r,64)
  if n>=2:entries[r[:n-2].decode('utf-16le')]=(u32(r,116),S.unpack_from('<Q',r,120)[0])
 i,size=entries.get('Workbook',entries.get('Book'))
 if size>=4096:return chain(i,fat,get)[:size]
 root,rs=entries['Root Entry'];mini_stream=chain(root,fat,get);mf=chain(u32(b,60),fat,get);mt=S.unpack('<%dI'%(len(mf)//4),mf);return chain(i,mt,lambda j:mini_stream[j*mini:(j+1)*mini])[:size]
def records(b,offset=0):
 while offset+4<=len(b):
  t,n=S.unpack_from('<HH',b,offset);yield offset,t,b[offset+4:offset+4+n];offset+=4+n
  if t==10:break
def read(path):
 b=cfb(path);rs=list(records(b)); ss=[r for _,t,r in rs if t in (0xfc,0x3c)]; total=u32(ss[0],4); si=0; pos=8
 def take(n):
  nonlocal si,pos
  out=b''
  while n:
   if pos==len(ss[si]):si+=1;pos=0
   k=min(n,len(ss[si])-pos);out+=ss[si][pos:pos+k];pos+=k;n-=k
  return out
 strings=[]
 for _ in range(total):
  n=u16(take(2));flag=take(1)[0];rich=u16(take(2)) if flag&8 else 0;ext=u32(take(4)) if flag&4 else 0;wide=flag&1;s=''
  while n:
   if pos==len(ss[si]):si+=1;pos=0;wide=take(1)[0]&1
   k=min(n,(len(ss[si])-pos)//(wide+1));assert k>0
   s+=take(k*(wide+1)).decode('utf-16le' if wide else 'latin1');n-=k
  take(rich*4+ext);strings.append(s)
 def rk(x):
  v=(S.unpack('<i',S.pack('<I',x))[0]>>2) if x&2 else S.unpack('<d',S.pack('<II',0,x&0xfffffffc))[0];return v/100 if x&1 else v
 cells={}
 for _,t,r in records(b,next(u32(r) for _,t,r in rs if t==0x85)):
  if t in (0xfd,0x203,0x27e,0xbd):
   row,col=S.unpack_from('<HH',r)
   if t==0xfd:cells[row,col]=strings[u32(r,6)]
   elif t==0x203:cells[row,col]=S.unpack_from('<d',r,6)[0]
   elif t==0x27e:cells[row,col]=rk(u32(r,6))
   else:
    for j in range((len(r)-6)//6):cells[row,col+j]=rk(u32(r,6+j*6))
 return [[cells.get((i,j),'') for j in range(max(c for _,c in cells)+1)] for i in range(max(r for r,_ in cells)+1)]
