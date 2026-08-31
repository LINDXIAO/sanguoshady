from PIL import ImageGrab
import multiprocessing
import pygetwindow
import pyautogui
import keyboard
import psutil
import numpy
import time
import json
import os

class CustomError(Exception):
    def __init__(self,message):
        self.message=message
class Fishing():
    standWidth=1318
    standHeight=754
    def __init__(self,window):
        self.window= window 
        self.left=window.left
        self.top=window.top
        self.jsonDir="./position.json"
        self.config=None
        self.GameInit()
    def WindowJudge(self,window):
        # 允许窗口尺寸在一定范围内变化，通过坐标缩放自适应
        return (0.5 < window.width / Fishing.standWidth < 2.0
                and 0.5 < window.height / Fishing.standHeight < 2.0)
    def GameInit(self):
        if not self.WindowJudge(self.window):
            raise CustomError("window size is not match!")
        else:
            self.config=dict(json.loads(self.__read(self.jsonDir)))
            # 根据实际窗口尺寸等比缩放全部坐标，兼容窗口大小变化
            scaleX = self.window.width / Fishing.standWidth
            scaleY = self.window.height / Fishing.standHeight
            for key, value in self.config.items():
                if isinstance(value, list) and len(value) == 2 and isinstance(value[0], (int, float)):
                    self.config[key] = [int(value[0]*scaleX), int(value[1]*scaleY)]
                elif isinstance(value, dict) and 'position1' in value:
                    for pos in ('position1', 'position2'):
                        value[pos] = [int(value[pos][0]*scaleX), int(value[pos][1]*scaleY)]
    def Click(self,position):
        pyautogui.click(self.left+position[0],self.top+position[1])
    def DragTo(self,position,speed):
        pyautogui.dragTo(self.left+position[0],self.top+position[1],duration=speed,button="left")
    def ClickDown(self,position,sleepTime):
        pyautogui.moveTo(self.left+position[0],self.top+position[1])
        pyautogui.mouseDown()
        time.sleep(sleepTime)
        pyautogui.mouseUp()
        
    def __read(self,file):
        f=open(file,'r',encoding="utf-8")
        res=f.read()
        f.close()
        return res
def StateFishing(CodeRun):
    while CodeRun.value:#不可更改！
        if keyboard.is_pressed('esc'):
            CodeRun.value=False
            exit(0)

def FishingRun(codeRun,runTime,slow,again,queue,queueNumber):
    p = psutil.Process(os.getpid())
    p.cpu_affinity([0])
    window = pygetwindow.getWindowsWithTitle('雷电模拟器')[0]
    fishingGame=Fishing(window)
    queueNumber.value=0
    queue.put((window.left,window.top))
    queue.put(fishingGame.config['slowColor'])
    queue.put(fishingGame.config['WatchRange'])
    time.sleep(0.1)
    queueNumber.value=1
    queue.put((window.left,window.top))
    queue.put(fishingGame.config['againColor'])
    queue.put(fishingGame.config['AgainRange'])
    time.sleep(0.1)
    while runTime>0 and codeRun.value:
        runTime-=1
        print("剩余%d次垂钓"%runTime)
        time.sleep(0.5)
        fishingGame.Click(fishingGame.config['beginButton'])
        time.sleep(0.5)
        fishingGame.DragTo(fishingGame.config['dragToPosition'],0.3)
        time.sleep(5.3)
        startTime=time.time()
        while codeRun:
            if time.time()-startTime>0.375:#0.375是指在稳定运行后，刺鱼的延迟时间，根据情况适当增加或者缩减
                break
        fishingGame.Click(fishingGame.config['liftingPosition'])
        sleepTime=2#2是指长按加速钓鱼力度的时间，根据情况适当增加或者缩减
        while codeRun.value:
            if slow.value:
                fishingGame.ClickDown(fishingGame.config['fishingButton'],sleepTime)
                break
        while codeRun.value:
            if slow.value :
                fishingGame.Click(fishingGame.config['fishingButton'])
            if again.value:
                fishingGame.Click(fishingGame.config['againButton'])
                break
    codeRun.value=False
    exit(0)

def WatchSpeed(codeRun,slow,queue,queueNumber):
    p = psutil.Process(os.getpid())
    p.cpu_affinity([0])
    while queueNumber.value!=0:
        pass
    window=queue.get()
    slowColor=queue.get()
    watchRange=queue.get()
    left,top=watchRange["position1"]
    right,down=watchRange["position2"]
    while codeRun.value:
        screenshot = numpy.array( ImageGrab.grab(bbox=(window[0]+left, window[1]+top, window[0]+right, window[1]+down)))
        # cv2.imshow('Image',cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR))
        # cv2.waitKey(1)
        screenshotShape=screenshot.shape
        cnt=0
        for i in range(screenshotShape[0]):
            for j in range(screenshotShape[1]):
                temp=screenshot[i][j]
                if ((int(temp[0])-slowColor[0])**2+(int(temp[1])-slowColor[1])**2+(int(temp[2])-slowColor[2])**2)**0.5>5.5:
                    cnt+=1
        slow.value= cnt/(screenshotShape[0]*screenshotShape[1])<0.5
    exit(0)

def WatchAgain(codeRun,again,queue,queueNumber):
    p = psutil.Process(os.getpid())
    p.cpu_affinity([0])
    while queueNumber.value!=1:
        pass
    window=queue.get()
    againColor=queue.get()
    watchRange=queue.get()
    left,top=watchRange["position1"]
    right,down=watchRange["position2"]
    while codeRun.value:
        screenshot = numpy.array( ImageGrab.grab(bbox=(window[0]+left, window[1]+top, window[0]+right, window[1]+down)))
        # cv2.imshow('Image',cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR))
        # cv2.waitKey(1)
        screenshotShape=screenshot.shape
        cnt=0
        for i in range(screenshotShape[0]):
            for j in range(screenshotShape[1]):
                temp=screenshot[i][j]
                if ((int(temp[0])-againColor[0])**2+(int(temp[1])-againColor[1])**2+(int(temp[2])-againColor[2])**2)**0.5<50:
                    cnt+=1
        again.value= cnt/(screenshotShape[0]*screenshotShape[1])>0.8
    exit(0)

if __name__ == '__main__':
    runTime=24# 运行次数
    codeRun = multiprocessing.Value('b', True)
    queueNumber = multiprocessing.Value('i', -1)
    slow = multiprocessing.Value('b', True)
    again= multiprocessing.Value('b', False)
    queue=multiprocessing.Queue(20)
    processList=[]
    processList.append(multiprocessing.Process(target=StateFishing, args=(codeRun,)))
    processList.append(multiprocessing.Process(target=FishingRun, args=(codeRun,runTime,slow,again,queue,queueNumber)))
    processList.append(multiprocessing.Process(target=WatchSpeed,args=(codeRun,slow,queue,queueNumber)))
    processList.append(multiprocessing.Process(target=WatchAgain,args=(codeRun,again,queue,queueNumber)))
    for each in processList:
        each.start()
    for each in processList:
        each.join()
