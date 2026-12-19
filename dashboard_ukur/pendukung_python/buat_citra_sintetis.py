import os, cv2, numpy as np
os.makedirs("img", exist_ok=True)
H,W=700,780
img=np.full((H,W,3),(38,40,42),np.uint8)
# penggaris 640 x 64 px
x0,y0=70,40
cv2.rectangle(img,(x0,y0),(x0+639,y0+63),(150,225,235),-1)
for cm in range(0,21):
    x=x0+int(round(cm*640/20)); x=min(x,x0+639)
    cv2.line(img,(x,y0),(x,y0+22),(40,40,40),2)
    for mm in range(1,10):
        xm=x0+int(round((cm+mm/10)*640/20))
        if xm<x0+639: cv2.line(img,(xm,y0),(xm,y0+9),(60,60,60),1)
    if cm<20: cv2.putText(img,str(cm),(x+4,y0+48),cv2.FONT_HERSHEY_SIMPLEX,0.5,(40,40,40),1,cv2.LINE_AA)
# buku 580 x 400 px
bx,by=100,190
cv2.rectangle(img,(bx,by),(bx+579,by+399),(205,150,85),-1)
cv2.rectangle(img,(bx+110,by+110),(bx+469,by+250),(240,240,240),-1)
cv2.putText(img,"BUKU TULIS",(bx+170,by+195),cv2.FONT_HERSHEY_SIMPLEX,1.1,(70,70,70),2,cv2.LINE_AA)
cv2.line(img,(bx+30,by),(bx+30,by+399),(170,115,55),3)
cv2.imwrite("img/sintetis.png",img)
