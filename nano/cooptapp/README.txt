= = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
Release Note - 

1. 



= = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
Release Note - 20260421

* readco2_v1_0_1_20260421

1. We turned to use common opencv method to try to read the data, it still failed on the last step.
2. This small project will be delayed, co2 ppm reading will be replaced by using vaisala co2 probe.

* readco2_v1_0_0_20260421

1. This script is going to process the stationary images from the real experiments and monitoring, for just a simple task like this, we do not necessarily need to train a 3-layer model, so we decided to use a third-party application called "pytesseract" to read the data but it failed.

* roiExtract_lcd_v1.0.0_20260418

1. The purpose of this script is to cut the specific roi from the first round training annotation dataset, which will be used to train the 2nd round dataset to let machine learn what is the roi for co2 ppm data reading.

2. It is worth note that this script will only work for dataset after being annotated using cvat.

* train_v1.0.3_20260418: ultimate version for sorting training data based on the current stage.

* train_v1.0.2_20260416

1. The initialization process has been standarlized, logic has been fixed so that this time file tree would not cause any issues.

2. Model::gen(): this function is used to generate a txt file, user may directly copy and paste the terminal command into terminal so that it will automatically go through the training process.

* train_v1.0.1_20260416

1. Path lib has formally replaced os lib.

2. To fit the file structure of ultralytics (yolo), all the file paths and names have been changed into lowercase letters.

* train_v1.0.0_20260415

1. Since we have a co2 sensor with a small screen to read the data manually, there is no mean that we can directly use other dev board or sbc to read data and send control command to it although it has the capability to control the exhaust fan and co2 injection, meanwhile it is not realistic for us to just stand in front of the screen to record data manually 24/7, so it motivates us to develop a ML/DL model to take image of the screen roi and try to recognize the number on it and store it later on locally for future analysis.

2. This initial version is going to process the data based on the annotation using cvat, as a beginner using model training pipeline, we only annotate the waiting for being trained dataset, purely being trained data (we guess there is a pre-set way to generate a certain train-valid-ratio dataset). Since training model using ultralytics requires specific file structure, even if users do not want any validation samples, it still require us to define a valid folder. In this case, we give users two options, users may either define a specific ratio as validation samples from the total training dataset pool, or decide to turn off this feature, so that to keep the structure, the validation data will be copied from train dataset.

Release Note - 20260414

* obco2_v1.0.4_20260414

1. for collecting data for training the model, we need to see the frame before saving the image so that using unsupervised function File::save() will not work for us. So we can only change File::CAM::ob() function, the following features were added:
(1). press "enter" will save the image.
(2). press "backspace" will break the observation process. keyboard interrupt will also terminate the procedure.

2. File::gptstamp(): general purpose time stamp function, this function will be used to generate a time stamp for the image, the reason for this function to be taken out as a single function is that it has been repeatedly used in both File::save() and File::CAM::ob().

* obco2_v1.0.3_20260410

1. File::CAM::ob(): issue found when running the code on raspberry pi 3b while opening web browser, the system will run into busy mode and realvnc will not work, to solve this, "create_preview_configuration" has been changed into "create_video_configuration". Also firefox browser has been deleted, chromium was used instead for better compatability with google drive.

Release Note - obco2_v1.0.2_20260404

1. File::save():
(1). This function has been changed which is more convenient to process data, all the data from the same day will be saved in the same folder.
(2). tstamp() and taq() functions were removed from this function because none of these two functions satisfy our requirement.

2.  In terms of the saved image format, although png will have more detailed information, it will cost so much space, we will make a comparison with jpg in the near future.

Release Note - 20260404

* obco2_v1.0.1_20260404

1. To make sure time stamp is corectly recorded for each image, both tstamp() and taq() from public lib were used. They are used in function File::save().

2. File::CAM::rec --> File::CAM::ob: becuase the function's aim is not to record video or any images, it is just used to check the functionality of the camera.

* obco2_v1.0.0_20260403

1. To prepare for the co-optimization real application for the container mini greenhouse, we first have to measure the co2 concentration level precisely and meanwhile make sure the data we record is correct as well. In our case, we have both high value industrial solution and cheap Hiletgo scd41 co2 sensors, for industrial solution data recording, because it is a fully mature and well-packaged product, there is no way we can export the data from it. We have a stupid but practical solution, to use a picamera to take images of the little screen for post-data processing.

2. In this initial version, we use classic class definition to store all the variables and basic setup for camera and data storage path. public lib will be imported using the latest method.


