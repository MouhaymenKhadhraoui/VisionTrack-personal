function [features, validPoints] = helperDetectAndExtractFeatures2(Igray, scaleFactor, numLevels)
 
numPoints = 600;

% Detect ORB features
points = detectORBFeatures(Igray, ScaleFactor=scaleFactor, NumLevels=numLevels);

% Select a subset of features, uniformly distributed throughout the image
points = selectUniform(points, numPoints, size(Igray, 1:2));

% Extract features
[features, validPoints] = extractFeatures(Igray, points);
end