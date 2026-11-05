import cv2
import os
count = 1

while (os.path.exists('C:/Users/matti/Desktop/test_video_split' + '/test'+str(count))):
    count = count+1
    
os.mkdir('C:/Users/matti/Desktop/test_video_split' + '/test'+str(count))


os.mkdir('C:/Users/matti/Desktop/test_video_split/test'+str(count) + '/outputSx')
os.mkdir('C:/Users/matti/Desktop/test_video_split/test'+str(count) + '/outputDx')
capturesx = cv2.VideoCapture('C:/Users/matti/Desktop/test_video_split/vid_sx_4.avi')
capturedx = cv2.VideoCapture('C:/Users/matti/Desktop/test_video_split/vid_dx_4.avi')

frameNrSx = 0
frameNrDx = 0

while (True):
    # process frames
    success, frame = capturesx.read()   	
    if success:
        cv2.imwrite(f'C:/Users/matti/Desktop/test_video_split/test'+str(count) + '/outputSx/frame_'+str(frameNrSx)+'.jpg', frame)
    else:
        break
    frameNrSx=frameNrSx+1
capturesx.release()

while (True):
    # process frames
    success, frame = capturedx.read()   	
    if success:
        cv2.imwrite(f'C:/Users/matti/Desktop/test_video_split/test'+str(count) + '/outputDx/frame_'+str(frameNrDx)+'.jpg', frame)
    else:
        break
    frameNrDx=frameNrDx+1
capturedx.release()








