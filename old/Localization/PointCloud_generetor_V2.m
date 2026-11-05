clear all
close all
%% Loading stereoparameters and defining file paths.
load C:\Users\matti\Desktop\Localization2\stereoParamsRicostruzioneAcqua.mat

stereoParams = stereoParamsRicostruzioneAcqua;

stereoParams.CameraParameters1.ImageSize = [480, 640];
stereoParams.CameraParameters2.ImageSize = [480, 640];

clear stereoParamsRicostruzioneAcqua

imageFolder1   = 'C:\Users\matti\Desktop\test_video_split\test35\outputSx';
imageFolder2   = 'C:\Users\matti\Desktop\test_video_split\test35\outputDx';

%% Reading all images in folders and reordering.
imds1 = dir(fullfile(imageFolder1,'*.jpg'));
imds2 = dir(fullfile(imageFolder2,'*.jpg'));

minLength = min([length(imds1) length(imds2)]);
T1 = struct2table(imds1);
T2 = struct2table(imds2);

sortedT1 = natsortrows(T1);
sortedT2 = natsortrows(T2);

imds1 = table2struct(sortedT1);
imds2 = table2struct(sortedT2);

%%Final pointcloud initialization using the first pair of images.
%  image_index_init = 1;
 image_index = 85;
% image_index = 57;
% last_photo = 218;
last_photo = 186;
baseFileName1 = imds1(image_index).name;
fullFileName1 = fullfile(imageFolder1, baseFileName1);
I1 = imread(fullFileName1);

baseFileName2 = imds2(image_index).name;
fullFileName2 = fullfile(imageFolder2, baseFileName2);
I2 = imread(fullFileName2);

%% Rectification of the first couple of images
[J1, J2] = rectifyStereoImages(I1,I2,stereoParams,'OutputView', 'Full');
%% Calculation of the disparityMap
disparityMap = disparitySGM(rgb2gray(J1),rgb2gray(J2));
%% Reconstruction of the 3D coordinates of each pixel from the disparityMap of the first pair of images
xyzPoints = reconstructScene(disparityMap,stereoParams);
% Conversion in meters and creation of the first pointcloud 
xyzPoints = xyzPoints ./ 1000;
ptCloud_merged = pointCloud(xyzPoints, 'Color', J1);

%% Loop for final pointcloud generation
for image_index = image_index:last_photo
    baseFileName1 = imds1(image_index).name;
    fullFileName1 = fullfile(imageFolder1, baseFileName1);
    I1 = imread(fullFileName1);

    baseFileName2 = imds2(image_index).name;
    fullFileName2 = fullfile(imageFolder2, baseFileName2);
    I2 = imread(fullFileName2);
    
    % Rectification of the first couple of images
    [J1, J2] = rectifyStereoImages(I1,I2,stereoParams,'OutputView', 'Full');
    
    
    % Generation of the disparityMap
    disparityMap = disparitySGM(rgb2gray(J1),rgb2gray(J2));
    
    % Reconstruction of the 3D coordinates of each pixel from the disparityMap of the first pair of images
    xyzPoints = reconstructScene(disparityMap,stereoParams);
    
   
    % Conversion to meters and creation of the first pointcloud
    xyzPoints = xyzPoints ./ 1000;
    ptCloud_mid = pointCloud(xyzPoints, 'Color', J1);
    
    % Merge the currently created point cloud with the previously pointcloud
    ptCloud_merged = pcmerge(ptCloud_merged, ptCloud_mid, 0.0001);
end
    

% Saving the pointcloud in a file .ply 
 pcwrite(ptCloud_merged, 'C:\Users\matti\Desktop\nuvolatest5.ply')


