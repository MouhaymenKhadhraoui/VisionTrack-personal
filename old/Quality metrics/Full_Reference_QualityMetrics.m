clear variables; dbstop if error;
image_1 = imread("C:\Users\matti\Desktop\test_video_split\test22\outputSx\frame_216.jpg");
image_2 = imread("C:\Users\matti\Desktop\final_result.jpeg");
 X = im2gray(image_1);
% X = reshape(image_1,2,[]);
 Y = im2gray(image_2);
% Y = reshape(image_2,2,[]);
[Gmag_1,Gdir_1] = imgradient(X,'sobel');
[Gmag_2,Gdir_2] = imgradient(Y,'sobel');
AG_1 = sum(sum(Gmag_1))./(sqrt(2)*(size(X,1)-1)*(size(X,2)-1));
AG_2 = sum(sum(Gmag_2))./(sqrt(2)*(size(Y,1)-1)*(size(Y,2)-1));
AG = AG_2 - AG_1
I_1 = entropy(image_1);
I_2 = entropy(image_2);
IE = I_2 - I_1
MSE = immse(image_2,image_1)
SSIM = ssim(image_2,image_1)