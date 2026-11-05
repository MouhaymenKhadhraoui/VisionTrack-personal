clear variables; dbstop if error;
load C:\Users\matti\Desktop\Localization2\stereoParamsCaseAir640x480.mat
stereoParams = stereoParamsCaseAir640x480;
clear stereoParamsCaseAir640x480

image_1 = imread("Risultati\Rocks 2\RGT3014_input.jpg");
image_2 = imread("Risultati\Rocks 2\final_result.jpeg");
UCIQE_value = UCIQE(image_2)
UIQM_value = UIQM(image_2)

T1 = [-80 0 0];
T2M = [  -85.3803 - 1.8090        4.9268 - 1.3341      -34.1617 - 14.0012 ];
T2P = [  -85.3803 + 1.8090        4.9268 + 1.3341      -34.1617 + 14.0012 ];
R1 = rmse(T1,T2M);
R2 = rmse(T1,T2P);
R_MSE = (R2+R1)/2


T1_W = [-80 0 0];
T2M_W = [  -67.1210 - 0.3466       -2.4970 - 0.2981        7.3242 - 3.6490  ];
T2P_W = [  -67.1210 + 0.3466       -2.4970 + 0.2981        7.3242 + 3.6490  ];
R1_W = rmse(T1_W,T2M_W);
R2_W = rmse(T1_W,T2P_W);
R_MSE_W = (R2_W+R1_W)/2