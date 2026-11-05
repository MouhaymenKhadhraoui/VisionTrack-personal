%% Loading stereoparameters and defining file paths.
load C:\Users\matti\Desktop\Localization2\stereoParamsRicostruzioneAcqua.mat

stereoParams_1_2 = stereoParamsRicostruzioneAcqua;

stereoParams_1_2.CameraParameters1.ImageSize = [480, 640];
stereoParams_1_2.CameraParameters2.ImageSize = [480, 640];

clear stereoParamsRicostruzioneAcqua

imageFolder1   = 'C:\Users\matti\Desktop\test_video_split\test35\outputSx';
imageFolder2   = 'C:\Users\matti\Desktop\test_video_split\test35\outputDx';


imds1 = dir(fullfile(imageFolder1,'*.jpg'));
imds2 = dir(fullfile(imageFolder2,'*.jpg'));

minLength = min([length(imds1) length(imds2)]);
T1 = struct2table(imds1);
T2 = struct2table(imds2);

sortedT1 = natsortrows(T1);
sortedT2 = natsortrows(T2);

imds1 = table2struct(sortedT1);
imds2 = table2struct(sortedT2);


mergeSize = 0.0015;

count = 0;
count = count+1;


%% PointCloud creation of the first frames
baseFileName1 = imds1(count).name;
fullFileName1 = fullfile(imageFolder1, baseFileName1);
Img1 = imread(fullFileName1);
% Img1=undistortImage(Img1, stereoParams_1_2.CameraParameters1);

baseFileName2 = imds2(count).name;
fullFileName2 = fullfile(imageFolder2, baseFileName2);
Img2 = imread(fullFileName2);
% Img2=undistortImage(Img2, stereoParams_1_2.CameraParameters2);

[J1, J2] = rectifyStereoImages(Img1,Img2,stereoParams_1_2,'OutputView', 'Full');

disparityMap = disparitySGM(rgb2gray(J1),rgb2gray(J2));

xyzPoints_1_2 = reconstructScene(disparityMap,stereoParams_1_2);
xyzPoints_1_2 = xyzPoints_1_2 ./ 1000;
ptCloudInit_1_2 = pointCloud(xyzPoints_1_2, 'Color', J1);

%% Localization of Camera 1
%Inspect the first image
currFrameIdx = 1;
imds          = imageDatastore(imageFolder1);
imds.Files= natsortrows(imds.Files);

currI = readimage(imds, currFrameIdx);
% currI=undistortImage(currI, stereoParams_1_2.CameraParameters1);
himage = imshow(currI);
% Set random seed for reproducibility
rng(0);
intrinsics = stereoParams_1_2.CameraParameters1.Intrinsics;% Detect and extract ORB features
scaleFactor = 1.2;
numLevels = 7;
numPoints = 800;
[preFeatures, prePoints] = helperDetectAndExtractFeatures(currI, scaleFactor, numLevels, numPoints); 

currFrameIdx = currFrameIdx + 1;

firstI       = currI; % Preserve the first frame 

isMapInitialized  = false;
% Map initialization loop
while ~isMapInitialized && currFrameIdx < numel(imds.Files)
    currI = readimage(imds, currFrameIdx);
% currI=undistortImage(currI, stereoParams_1_2.CameraParameters1);

    [currFeatures, currPoints] = helperDetectAndExtractFeatures(currI, scaleFactor, numLevels, numPoints); 
    
    currFrameIdx = currFrameIdx + 1;
    
    % Find putative feature matches
    indexPairs = matchFeatures(preFeatures, currFeatures, Unique=true, ...
        MaxRatio=0.7, MatchThreshold=30);
    
    preMatchedPoints  = prePoints(indexPairs(:,1),:);
    currMatchedPoints = currPoints(indexPairs(:,2),:);

    % If not enough matches are found, check the next frame
    minMatches = 80;
    if size(indexPairs, 1) < minMatches
        continue
    end
    
    preMatchedPoints  = prePoints(indexPairs(:,1),:);
    currMatchedPoints = currPoints(indexPairs(:,2),:);
    
    % Compute homography and evaluate reconstruction
    [tformH, scoreH, inliersIdxH] = helperComputeHomography(preMatchedPoints, currMatchedPoints);


    % Compute fundamental matrix and evaluate reconstruction
    [tformF, scoreF, inliersIdxF] = helperComputeFundamentalMatrix(preMatchedPoints, currMatchedPoints);
    
    % Select the model based on a heuristic
    ratio = scoreH/(scoreH + scoreF);
    ratioThreshold = 0.45;
    if ratio > ratioThreshold
        inlierTformIdx = inliersIdxH;
        tform          = tformH;
    else
        inlierTformIdx = inliersIdxF;
        tform          = tformF;
    end

    % Computes the camera location up to scale. Use half of the 
    % points to reduce computation
    inlierPrePoints  = preMatchedPoints(inlierTformIdx);
    inlierCurrPoints = currMatchedPoints(inlierTformIdx);
    [relPose, validFraction] = estrelpose(tform, intrinsics, ...
        inlierPrePoints(1:2:end), inlierCurrPoints(1:2:end));
    
    % If not enough inliers are found, move to the next frame
     if validFraction < 0.9 || numel(relPose)==3
        continue
    end
    
    % Triangulate two views to obtain 3-D map points
    minParallax = 1; % In degrees
    [isValid, xyzWorldPoints, inlierTriangulationIdx] = helperTriangulateTwoFrames(...
        rigidtform3d, relPose, inlierPrePoints, inlierCurrPoints, intrinsics, minParallax);
    
    if ~isValid
        continue
    end
    % Get the original index of features in the two key frames
    indexPairs = indexPairs(inlierTformIdx(inlierTriangulationIdx),:);
    
    isMapInitialized = true;
    
    disp(['Map initialized with frame 1 and frame ', num2str(currFrameIdx-1)])
end % End of map initialization loop

% Create an empty imageviewset object to store key frames
vSetKeyFrames = imageviewset;

% Create an empty worldpointset object to store 3-D map points
mapPointSet   = worldpointset;

% Add the first key frame. Place the camera associated with the first 
% key frame at the origin, oriented along the Z-axis
preViewId     = 1;
vSetKeyFrames = addView(vSetKeyFrames, preViewId, rigidtform3d, Points=prePoints,...
    Features=preFeatures.Features);

% Add the second key frame
currViewId    = 2;
vSetKeyFrames = addView(vSetKeyFrames, currViewId, relPose, Points=currPoints,...
    Features=currFeatures.Features);

% Add connection between the first and the second key frame
vSetKeyFrames = addConnection(vSetKeyFrames, preViewId, currViewId, relPose, Matches=indexPairs);

% Add 3-D map points
[mapPointSet, newPointIdx] = addWorldPoints(mapPointSet, xyzWorldPoints);
% disp(mapPointSet)
% Add observations of the map points
preLocations  = prePoints.Location;
currLocations = currPoints.Location;
preScales     = prePoints.Scale;
currScales    = currPoints.Scale;

% Add image points corresponding to the map points in the first key frame
mapPointSet   = addCorrespondences(mapPointSet, preViewId, newPointIdx, indexPairs(:,1));

% Add image points corresponding to the map points in the second key frame
mapPointSet   = addCorrespondences(mapPointSet, currViewId, newPointIdx, indexPairs(:,2));

% Run full bundle adjustment on the first two key frames
tracks       = findTracks(vSetKeyFrames);
cameraPoses  = poses(vSetKeyFrames);

[refinedPoints, refinedAbsPoses] = bundleAdjustment(xyzWorldPoints, tracks, ...
    cameraPoses, intrinsics, FixedViewIDs=1, PointsUndistorted=true, AbsoluteTolerance=1e-7,...
    RelativeTolerance=1e-15, MaxIteration=20, ...
    Solver="preconditioned-conjugate-gradient");

% Scale the map and the camera pose using the median depth of map points
medianDepth   = median(vecnorm(refinedPoints.'));
refinedPoints = refinedPoints / medianDepth;

refinedAbsPoses.AbsolutePose(currViewId).Translation = ...
    refinedAbsPoses.AbsolutePose(currViewId).Translation / medianDepth;
relPose.Translation = relPose.Translation/medianDepth;

% Update key frames with the refined poses
vSetKeyFrames = updateView(vSetKeyFrames, refinedAbsPoses);
vSetKeyFrames = updateConnection(vSetKeyFrames, preViewId, currViewId, relPose);

% Update map points with the refined positions
mapPointSet = updateWorldPoints(mapPointSet, newPointIdx, refinedPoints);

% Update view direction and depth 
mapPointSet = updateLimitsAndDirection(mapPointSet, newPointIdx, vSetKeyFrames.Views);

% Update representative view
mapPointSet = updateRepresentativeView(mapPointSet, newPointIdx, vSetKeyFrames.Views);

% Visualize matched features in the current frame
%close(hfeature.Parent.Parent);
featurePlot   = helperVisualizeMatchedFeatures(currI, currPoints(indexPairs(:,2)));
% Visualize initial map points and camera trajectory
mapPlot       = helperVisualizeMotionAndStructure(vSetKeyFrames, mapPointSet);

% Show legend
showLegend(mapPlot);
% ViewId of the current key frame
currKeyFrameId   = currViewId;

% ViewId of the last key frame
lastKeyFrameId   = currViewId;

% Index of the last key frame in the input image sequence
lastKeyFrameIdx  = currFrameIdx - 1; 

% Indices of all the key frames in the input image sequence
addedFramesIdx   = [1; lastKeyFrameIdx];

isLoopClosed     = false;

i = 2;

% Main loop
isLastFrameKeyFrame = true;
while ~isLoopClosed && currFrameIdx < numel(imds.Files)  
    currI = readimage(imds, currFrameIdx);
%     currI=undistortImage(currI, stereoParams_1_2.CameraParameters1);

    [currFeatures, currPoints] = helperDetectAndExtractFeatures(currI, scaleFactor, numLevels, numPoints);
    %currPose = rigidtform3d;
    % Track the last key frame
    % mapPointsIdx:   Indices of the map points observed in the current frame
    % featureIdx:     Indices of the corresponding feature points in the 
    %                 current frame
    [currPose, mapPointsIdx, featureIdx] = helperTrackLastKeyFrame(mapPointSet, ...
        vSetKeyFrames.Views, currFeatures, currPoints, lastKeyFrameId, intrinsics, scaleFactor);
    
    % Track the local map and check if the current frame is a key frame.
    % A frame is a key frame if both of the following conditions are satisfied:
    %
    % 1. At least 20 frames have passed since the last key frame or the
    %    current frame tracks fewer than 100 map points.
    % 2. The map points tracked by the current frame are fewer than 90% of
    %    points tracked by the reference key frame.
    %
    % Tracking performance is sensitive to the value of numPointsKeyFrame.  
    % If tracking is lost, try a larger value.
    %
    % localKeyFrameIds:   ViewId of the connected key frames of the current frame
    numSkipFrames     = 20;
    numPointsKeyFrame = 80;
    [localKeyFrameIds, currPose, mapPointsIdx, featureIdx, isKeyFrame] = ...
        helperTrackLocalMap(mapPointSet, vSetKeyFrames, mapPointsIdx, ...
        featureIdx, currPose, currFeatures, currPoints, intrinsics, scaleFactor, numLevels, ...
        isLastFrameKeyFrame, lastKeyFrameIdx, currFrameIdx, numSkipFrames, numPointsKeyFrame);

    % Visualize matched features
    updatePlot(featurePlot, currI, currPoints(featureIdx));
    
    if ~isKeyFrame
        currFrameIdx        = currFrameIdx + 1;
        isLastFrameKeyFrame = false;
        continue
    else
        isLastFrameKeyFrame = true;
    end
    
    % Update current key frame ID
    currKeyFrameId  = currKeyFrameId + 1;
    
    % Add the new key frame 
    [mapPointSet, vSetKeyFrames] = helperAddNewKeyFrame(mapPointSet, vSetKeyFrames, ...
        currPose, currFeatures, currPoints, mapPointsIdx, featureIdx, localKeyFrameIds);
    
    % Remove outlier map points that are observed in fewer than 3 key frames
    mapPointSet = helperCullRecentMapPoints(mapPointSet, mapPointsIdx, newPointIdx);
    
    % Create new map points by triangulation
    minNumMatches = 10;
    minParallax   = 3;
    [mapPointSet, vSetKeyFrames, newPointIdx] = helperCreateNewMapPoints(mapPointSet, vSetKeyFrames, ...
        currKeyFrameId, intrinsics, scaleFactor, minNumMatches, minParallax);
    
    % Local bundle adjustment
    [refinedViews, dist] = connectedViews(vSetKeyFrames, currKeyFrameId, MaxDistance=2);
    refinedKeyFrameIds = refinedViews.ViewId;
    fixedViewIds = refinedKeyFrameIds(dist==2);
    fixedViewIds = fixedViewIds(1:min(10, numel(fixedViewIds)));

    % Refine local key frames and map points
    [mapPointSet, vSetKeyFrames, mapPointIdx] = bundleAdjustment(...
        mapPointSet, vSetKeyFrames, [refinedKeyFrameIds; currKeyFrameId], intrinsics, ...
        FixedViewIDs=fixedViewIds, PointsUndistorted=true, AbsoluteTolerance=1e-7,...
        RelativeTolerance=1e-16, Solver="preconditioned-conjugate-gradient", ...
        MaxIteration=10);

    % Update view direction and depth
    mapPointSet = updateLimitsAndDirection(mapPointSet, mapPointIdx, vSetKeyFrames.Views);
    
    % Update representative view
    mapPointSet = updateRepresentativeView(mapPointSet, mapPointIdx, vSetKeyFrames.Views);
    
    % Visualize 3D world points and camera trajectory
    updatePlot(mapPlot, vSetKeyFrames, mapPointSet);
    
    %Extract information from currPose
    R=currPose.Rotation;
    t=currPose.Translation;
    currtform= rigidtform3d(R,t);
    
    % Final pointcloud creation from the second pair of images and merge
    % with the pointcloud previously generated from the first pair of
    % images
    baseFileName1 = imds1(i).name;
    fullFileName1 = fullfile(imageFolder1, baseFileName1);
    Img1 = imread(fullFileName1);
%     Img1=undistortImage(Img1, stereoParams_1_2.CameraParameters1);

    baseFileName2 = imds2(i).name;
    fullFileName2 = fullfile(imageFolder2, baseFileName2);
    Img2 = imread(fullFileName2);
%     Img2=undistortImage(Img2, stereoParams_1_2.CameraParameters2);

    [J1, J2] = rectifyStereoImages(Img1,Img2,stereoParams_1_2,'OutputView', 'Full');

    disparityMap = disparitySGM(rgb2gray(J1),rgb2gray(J2));

    xyzPoints_1_2 = reconstructScene(disparityMap,stereoParams_1_2);
    xyzPoints_1_2 = xyzPoints_1_2 ./ 1000;
    ptCloud_1_2 = pointCloud(xyzPoints_1_2, 'Color', J1);

    

    ptCloud_1_2=pctransform(ptCloud_1_2,currtform);
    

    if i == 2
      ptCloudScene_1_2 = pcmerge(ptCloudInit_1_2, ptCloud_1_2, mergeSize);
      
    else
      ptCloudScene_1_2 = pcmerge(ptCloudScene_1_2, ptCloud_1_2, mergeSize);
    end

%     %% Create a streaming point cloud viewer for Video1 e Video2
%     player3D_1_2 = pcplayer([-1, 1], [-1, 1], [0, 1], 'VerticalAxis', 'y', 'VerticalAxisDir', 'down');
%     % Visualize the point cloud
%     view(player3D_1_2, ptCloudScene_1_2);
    
    
    % Update IDs and indices
    i=i+1;

    lastKeyFrameId  = currKeyFrameId;
    lastKeyFrameIdx = currFrameIdx;
    addedFramesIdx  = [addedFramesIdx; currFrameIdx]; %#ok<AGROW>
    currFrameIdx    = currFrameIdx + 1;
end % End of main loop

% %% Create a streaming point cloud viewer for Video1 e Video2
 player3D_1_2 = pcplayer([-10, 10], [-10, 10], [0, 10], 'VerticalAxisDir', 'Up');
% % Visualize the point cloud
 view(player3D_1_2, ptCloudScene_1_2);

 % Saving the pointcloud in a file .ply
 pcwrite(ptCloudScene_1_2, 'C:\Users\matti\Desktop\nuvolatest.ply')