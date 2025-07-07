from naoqi import ALProxy
import time
import random

# --- Robot Connection Settings ---
IP = "10.8.73.25"   # Replace with your robot's IP address
PORT = 9559

# --- Global NAOqi Proxies ---
tts = None
posture = None
motion = None
sr = None
mem = None
anim = None
face = None
audio_loc = None
video_device = None
color_blob_detection = None 
tracker = None
try:
    tts = ALProxy("ALTextToSpeech", IP, PORT)
    posture = ALProxy("ALRobotPosture", IP, PORT)
    motion = ALProxy("ALMotion", IP, PORT)
    sr = ALProxy("ALSpeechRecognition", IP, PORT)
    mem = ALProxy("ALMemory", IP, PORT)
    anim = ALProxy("ALAnimationPlayer", IP, PORT)
    face = ALProxy("ALFaceDetection", IP, PORT)
    audio_loc = ALProxy("ALAudioSourceLocalization", IP, PORT)
    video_device = ALProxy("ALVideoDevice", IP, PORT)
    color_blob_detection = ALProxy("ALColorBlobDetection", IP, PORT)
    tracker = ALProxy("ALTracker", IP, PORT)
    print("Successfully connected to NAOqi modules.")

except Exception as e:
    print("Error connecting to NAOqi proxies. Please check IP/Port and robot status: {}".format(e))
    exit(1)

# --- Initial Camera Settings for Color Blob Detection ---
if color_blob_detection.getAutoExposure():
    color_blob_detection.setAutoExposure(False)
    print("Set camera auto exposure to False for color blob detection.")


# --- ALColorBlobDetection Specific Constants ---
COLOR_DETECTION_THRESHOLD = 30 # From 0 to 255. Lower = more strict match.
MIN_BLOB_SIZE_PIXELS = 1000 # Minimum size of the blob in pixels. Adjust based on camera resolution.
COLOR_DETECTION_TIMEOUT_SECONDS = 10 # How long to wait for a color to be detected

# --- Defined Colors for Recognition (RGB tuples) ---
COLOR_MAP = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "pink": (255, 192, 203),
    "brown": (139, 69, 19)
}

# --- CAMERA_CLIENT_NAME needs to be defined if ALVideoDevice.unsubscribe is used in finally block ---
CAMERA_CLIENT_NAME = "python_client" # Default name, ensure consistency if changed elsewhere

# --- Helper Functions ---

def safe_set_vocabulary(vocab_list, subscription_name="Test_ASR"):
    """
    Sets the vocabulary for ALSpeechRecognition, ensuring proper unsubscription
    and pausing/resuming during vocabulary changes to prevent errors.
    """
    print("Setting vocabulary for '{}' to: {}".format(subscription_name, vocab_list))
    try:
        sr.unsubscribe(subscription_name)
        print("Unsubscribed '{}' (if previously subscribed).".format(subscription_name))
        time.sleep(0.2)
    except RuntimeError:
        pass # Not subscribed, no problem
    except Exception as e:
        print("Error during unsubscribe for '{}': {}".format(subscription_name, e))
    
    sr.pause(True)
    sr.setVocabulary(vocab_list, False)
    sr.pause(False)
    print("Vocabulary set and recognition resumed for '{}'.".format(subscription_name))

def wait_for_word(target_word, subscription_name="Test_ASR", timeout_seconds=10):
    """
    Listens for a specific target word for a given timeout period.
    Returns True if target_word is recognized, False otherwise.
    Crucially, it handles clearing "WordRecognized" from memory to prevent stale data issues.
    """
    print("Listening for: '{}' with subscription '{}'".format(target_word, subscription_name))
    
    # --- IMPORTANT FIX: Clear old WordRecognized data before starting new listening ---
    try:
        mem.removeData("WordRecognized")
        print("Cleared previous 'WordRecognized' data for a fresh start.")
    except RuntimeError:
        pass # Data not present, no issue.
    except Exception as e:
        print("Warning: Could not clear WordRecognized data before listening: {}".format(e))

    safe_set_vocabulary([target_word], subscription_name)
    
    try:
        sr.subscribe(subscription_name)
        print("Subscribed to speech recognition with '{}'.".format(subscription_name))
    except RuntimeError as e:
        print("ERROR: Failed to subscribe to speech recognition for '{}': {}".format(subscription_name, e))
        return False # Cannot proceed if subscription fails
    
    start_time = time.time()
    CONFIDENCE_THRESHOLD = 0.4 
    
    recognized_successfully = False

    while time.time() - start_time < timeout_seconds:
        try:
            word_recognized_data = mem.getData("WordRecognized")
            # Check if data exists, if it's our target word, and if confidence is high enough
            if word_recognized_data and word_recognized_data[0] == target_word and \
               word_recognized_data[1] > CONFIDENCE_THRESHOLD:
                print("Recognized '{}' with confidence {:.2f}.".format(word_recognized_data[0], word_recognized_data[1]))
                recognized_successfully = True
                break # Exit the while loop immediately
        except RuntimeError:
            pass # No data yet or data not ready
        except Exception as e:
            print("An unexpected error occurred while checking WordRecognized in wait_for_word: {}".format(e))
        time.sleep(0.1) # Check frequently but don't busy-wait
    
    # --- Always unsubscribe from the speech recognition service ---
    try:
        sr.unsubscribe(subscription_name)
        print("Unsubscribed from speech recognition '{}'.".format(subscription_name))
    except RuntimeError:
        pass # Already unsubscribed or never subscribed
    except Exception as e:
        print("Error during unsubscribe for '{}' in wait_for_word finally: {}".format(subscription_name, e))

    # --- IMPORTANT FIX: Clear WordRecognized data ONLY if this function successfully recognized its target word ---
    if recognized_successfully:
        try:
            mem.removeData("WordRecognized")
            print("Cleared 'WordRecognized' after successful recognition of '{}'.".format(target_word))
        except RuntimeError:
            pass # Data might already be gone or not present
        except Exception as e:
            print("Warning: Could not clear WordRecognized after successful recognition: {}".format(e))
            
    return recognized_successfully

# Placeholder for other functions - ensure they are present in your full script
def animal_mode():
    tts.say("I can mimic animals!")
    print("Animal mode activated. Implement animal sounds/actions.")

def come_here_mode():
    tts.say("I'm trying to find where you are!")
    print("Come here mode activated. Implement audio source localization.")
def follow_me_mode():
    tts.say("Okay, I will follow your face. Please stand in front of me.")
    print("\n--- Follow Me Mode Activated. Tracking face... ---")

    # Ensure robot is standing and ready to move
    motion.wakeUp()
    posture.goToPosture("Stand", 0.5)
    time.sleep(1.0) # Give it a moment to stabilize

    # --- IMPORTANT: Unsubscribe from other potential camera users first ---
    # ALTracker needs exclusive camera access.
    try:
        face.unsubscribe("my_face_detector") # Assuming this is the ID used elsewhere for face detection
        print("Unsubscribed ALFaceDetection to free up camera for tracking.")
    except RuntimeError:
        pass # Not subscribed, no problem
    except Exception as e:
        print("Warning: Error unsubscribing ALFaceDetection: {}".format(e))
    
    try:
        color_blob_detection.unsubscribe("ColorGameBlobDetector") # Unsubscribe from color if active
        print("Unsubscribed ALColorBlobDetection to free up camera for tracking.")
    except RuntimeError:
        pass # Not subscribed, no problem
    except Exception as e:
        print("Warning: Error unsubscribing ALColorBlobDetection: {}".format(e))


    try:
        # Set up ALTracker for face tracking
        targetName = "Face"
        faceWidth = 0.10 # [meters] Average width of a human face for estimation
        tracker.setTarget(targetName, faceWidth)

        # Set mode to "Move" so the robot will walk to follow the target
        tracker.setMode("Move")
        
        # Optional: Set engagement distance (how close NAO tries to get to the target)
        # Default is usually okay, but you can adjust.
        # tracker.setEngagementDistance(0.8) # Try to maintain 0.8 meters from the target

        # Start tracking
        tracker.track(targetName)
        print("ALTracker is now tracking a face. Say 'stop following' to end.")
        tts.say("I am tracking now. Say stop following to make me stop.")

        # --- Listen for "stop following" command ---
        # We use wait_for_word which handles its own subscription and unsubscription
        stop_command_heard = False
        start_tracking_time = time.time()
        TRACKING_DURATION_LIMIT = 300 # Limit tracking to 5 minutes for safety/testing

        while not stop_command_heard and (time.time() - start_tracking_time < TRACKING_DURATION_LIMIT):
            stop_command_heard = wait_for_word("stop following", "FollowMe_Stop_ASR", timeout_seconds=5)
            if not stop_command_heard:
                # If "stop following" wasn't heard, check if it timed out or if tracking is still active
                if time.time() - start_tracking_time >= TRACKING_DURATION_LIMIT:
                    tts.say("I have been following for a while. I will stop now.")
                    print("Follow me timed out after {} seconds.".format(TRACKING_DURATION_LIMIT))
                    break # Exit loop due to timeout
                time.sleep(1) # Small pause before next check

        if stop_command_heard:
            tts.say("Okay, I will stop following.")
            print("Recognized 'stop following'. Stopping tracker.")

    except Exception as e:
        print("An error occurred during follow me: {}".format(e))
        tts.say("I had trouble following you. I will stop now.")
    finally:
        # --- Clean up ALTracker ---
        try:
            tracker.stopTracker()
            print("ALTracker stopped.")
        except Exception as e:
            print("Error stopping ALTracker: {}".format(e))
        
        # Reset tracker mode to a less intrusive default (e.g., Head only tracking)
        try:
            tracker.setMode("Head")
            print("ALTracker mode reset to Head (tracking head only).")
        except Exception as e:
            print("Error resetting ALTracker mode: {}".format(e))

        # Ensure robot body is relaxed or in a default pose after movement
        # If you want it to stand still, use: posture.goToPosture("Stand", 0.5)
        # If you want it to relax completely, use: motion.setStiffnesses("Body", 0.0)
        motion.setStiffnesses("Body", 0.0) # Relax robot
        print("Robot body relaxed after follow me.")

def face_mode():
    tts.say("I'm looking for your face!")
    print("Face mode activated. Implement face detection logic.")

def griddy_dance():
    tts.say("Here's my griddy dance!")
    print("Griddy dance activated. Implement animation.")

# --- Color Game Function ---
def color_game():
    """
    Initiates a color recognition game where NAO asks for a specific color
    and uses ALColorBlobDetection to verify if it sees it.
    """
    print("\n--- Color Recognition Game Activated ---")
    tts.say("Let's play a color game!")
    tts.say("I will ask you to show me an object of a specific color.")
    
    play_again = True
    while play_again:
        # Choose a random color from the map
        chosen_color_name = random.choice(list(COLOR_MAP.keys())) # Use list() for Python 3 compatibility
        chosen_color_rgb = COLOR_MAP[chosen_color_name]
        
        tts.say("Can you please show me something " + chosen_color_name + "?")
        print("Asking for color: {} (RGB: {})".format(chosen_color_name, chosen_color_rgb))

        # Configure ALColorBlobDetection for the chosen color
        blob_subscriber_id = "ColorGameBlobDetector" # Define it here for consistency in try/finally
        try:
            color_blob_detection.setColor(chosen_color_rgb[0], chosen_color_rgb[1], chosen_color_rgb[2], COLOR_DETECTION_THRESHOLD)
            color_blob_detection.setObjectProperties(MIN_BLOB_SIZE_PIXELS, 0.1, "Unknown")
            
            # --- START DETECTION ---
            # This is the correct way to start ALColorBlobDetection and have it publish to ALMemory
            color_blob_detection.subscribe(blob_subscriber_id)
            print("Subscribed ALColorBlobDetection module with ID '{}' to start detection.".format(blob_subscriber_id))

            tts.say("Ready!")
            time.sleep(1.0) # Give user a moment to position the object

            blob_detected = False
            start_time = time.time()
            print("Waiting for {} blob...".format(chosen_color_name))

            while time.time() - start_time < COLOR_DETECTION_TIMEOUT_SECONDS:
                # --- GET DATA FROM ALMEMORY ---
                # The results are published by ALColorBlobDetection to this key
                blob_data = mem.getData("ALColorBlobDetection/BlobDetected")
                
                # blob_data is a list of lists if blobs are detected.
                # Example: [[timeStamp, blob_id, x, y, radius, angleX, angleY], ...]
                if blob_data and len(blob_data) > 0:
                    blob_detected = True
                    # It's good practice to clear the event data once processed
                    try:
                        mem.removeData("ALColorBlobDetection/BlobDetected") # Clear the new correct key
                    except RuntimeError:
                        pass # Data might already be gone
                    break # Blob detected, exit loop
                time.sleep(0.1) # Check frequently

            if blob_detected:
                tts.say("Yes! I see a " + chosen_color_name + " object! Good job!")
                print("NAO detected the {} blob.".format(chosen_color_name))
            else:
                tts.say("I couldn't see a " + chosen_color_name + " object this time. Let's try another color.")
                print("NAO did not detect the {} blob.".format(chosen_color_name))

        except Exception as e:
            print("Error during color blob detection: {}".format(e))
            tts.say("I had trouble with my eyes. Let's try again.")
        finally:
            # --- ALWAYS UNSUBSCRIBE ALColorBlobDetection ---
            try:
                color_blob_detection.unsubscribe(blob_subscriber_id)
                print("Unsubscribed ALColorBlobDetection module ID '{}'.".format(blob_subscriber_id))
            except RuntimeError:
                pass # Already unsubscribed or never subscribed
            except Exception as e:
                print("Error unsubscribing ALColorBlobDetection: {}".format(e))
            
            # This mem.unsubscribeToEvent was incorrect for this module and has been removed
            # try:
            #     mem.unsubscribeToEvent("ALTracker/ColorBlobDetected", blob_subscriber_id)
            #     print("Unsubscribed from ALTracker/ColorBlobDetected event '{}'.".format(blob_subscriber_id))
            # except RuntimeError:
            #     pass 
            # except Exception as e:
            #     print("Error unsubscribing ALTracker/ColorBlobDetected: {}".format(e))

        tts.say("Do you want to play again? Say yes or no.")
        
        # --- Updated logic for "Play again?" response ---
        heard_yes = wait_for_word("yes", "ColorGame_Response", timeout_seconds=5)
        if heard_yes:
            play_again = True
            tts.say("Great! Let's play again.")
        else:
            # If "yes" wasn't heard, try listening for "no"
            heard_no = wait_for_word("no", "ColorGame_Response", timeout_seconds=5)
            if heard_no:
                play_again = False
                tts.say("Okay, thanks for playing!")
            else:
                # If neither "yes" nor "no" was heard
                play_again = False
                tts.say("I didn't hear a clear answer. Let's stop for now.")
                print("No clear answer, exiting color game.")
        
        # The mem.removeData("WordRecognized") calls are now handled by wait_for_word itself.



# --- Main Command Dispatcher ---
def command_mode():
    """
    Listens for main commands and dispatches to appropriate functions.
    """
    print("\n--- Command Mode Activated ---")
    commands_list = ["sit", "stand", "greeting", "face mode", "animal", "come here", "griddy", "turn off", "color game","follow me"]
    print("Available commands: {}".format(", ".join(commands_list)))
    
    # Using a distinct subscription name for command mode
    command_subscription_name = "CommandMode_ASR"
    safe_set_vocabulary(commands_list, command_subscription_name)
    
    try:
        sr.subscribe(command_subscription_name)
        print("Subscribed to ALSpeechRecognition for {}.".format(command_subscription_name))
    except RuntimeError as e:
        print("ERROR: Failed to subscribe to speech recognition for CommandMode: {}".format(e))
        tts.say("I cannot listen for commands right now.")
        return

    COMMAND_LISTEN_TIMEOUT_SECONDS = 10
    SPEECH_CONFIDENCE_THRESHOLD = 0.4
    
    start_time = time.time()
    command_executed = False # Flag to track if a command was recognized and handled

    while time.time() - start_time < COMMAND_LISTEN_TIMEOUT_SECONDS:
        try:
            word_data = mem.getData("WordRecognized")
            if word_data and word_data[1] > SPEECH_CONFIDENCE_THRESHOLD:
                recognized_command = word_data[0]
                print("Recognized command: '{}' with confidence {:.2f}.".format(recognized_command, word_data[1]))
                
                # Clear the recognized word immediately after processing it
                try:
                    mem.removeData("WordRecognized")
                    print("Cleared 'WordRecognized' after processing command.")
                except RuntimeError:
                    pass # Data might already be gone
                
                # Unsubscribe before executing potentially long-running commands
                try:
                    sr.unsubscribe(command_subscription_name)
                    print("Unsubscribed from {} (before executing command).".format(command_subscription_name))
                except RuntimeError:
                    pass
                except Exception as e:
                    print("Error during unsubscribe for {}: {}".format(command_subscription_name, e))

                command_executed = True # Set flag

                if recognized_command == "sit":
                    tts.say("Going down")
                    posture.goToPosture("Sit", 0.5)
                elif recognized_command == "stand":
                    motion.wakeUp()
                    tts.say("Getting up")
                    posture.goToPosture("Stand", 0.5)
                elif recognized_command == "greeting":
                    tts.post.say("Good morning everyone!")
                    anim.run("animations/Stand/Gestures/Hey_1", _async=True)
                elif recognized_command == "face mode":
                    face_mode()
                elif recognized_command == "come here":
                    come_here_mode()
                elif recognized_command == "animal":
                    animal_mode()
                elif recognized_command == "griddy":
                    griddy_dance()
                elif recognized_command == "turn off":
                    tts.say("Are you sure you want me to turn off?")
                    tts.say("Okay, shutting down now. Goodbye!")
                    motion.rest()
                    time.sleep(2)
                    return 
                elif recognized_command == "color game":
                    color_game()
                elif recognized_command == "follow me":
                    follow_me_mode()
                
                break # Exit the command_mode loop after executing a command
        except RuntimeError:
            pass # No data yet or data not ready
        except Exception as e:
            print("An unexpected error occurred in command_mode loop: {}".format(e))
        time.sleep(0.1)

    # Ensure unsubscribe even if no command was recognized or an error occurred
    if not command_executed: # Only unsubscribe if we haven't already by executing a command
        try:
            sr.unsubscribe(command_subscription_name)
            print("Unsubscribed from {} (after loop completes without command).".format(command_subscription_name))
        except RuntimeError:
            pass
        except Exception as e:
            print("Error during unsubscribe from {}: {}".format(command_subscription_name, e))
    print("Command mode ended.")


# --- Main Program Execution ---
if __name__ == "__main__":
    print("\n--- Starting Main Program Loop ---")
    tts.say("Hello. I am ready to start.")
    
    MAIN_WAKE_WORD = "hey nao"
    MAIN_WAKE_WORD_TIMEOUT_SECONDS = 60

    try:
        while True:
            print("\nWaiting for wake word: '{}'...".format(MAIN_WAKE_WORD))
            # wait_for_word now handles its own WordRecognized cleanup
            if wait_for_word(MAIN_WAKE_WORD, subscription_name="MainWakeWord_ASR", 
                             timeout_seconds=MAIN_WAKE_WORD_TIMEOUT_SECONDS):
                tts.say("Yes?")
                # No need to removeData here, wait_for_word handles it
                command_mode()
            else:
                print("No wake word heard for {} seconds. Going to rest.".format(MAIN_WAKE_WORD_TIMEOUT_SECONDS))
                tts.say("No one is talking to me. I will rest now.")
                motion.setStiffnesses("Body", 0.0)
            time.sleep(0.5) # Small pause before checking wake word again
            
    except KeyboardInterrupt:
        print("\nProgram interrupted by user (Ctrl+C). Cleaning up...")
    except Exception as e:
        print("An unhandled error occurred in the main loop: {}".format(e))
    finally:
        print("\nPerforming final cleanup to ensure all modules are unsubscribed and robot is relaxed...")
        # Comprehensive cleanup block
        cleanup_proxies = {
            face: "FaceMode",
            sr: "FaceMode_ASR",
            # Add other sr subscriptions from your helper functions if they persist
            sr: "AnimalMode_ASR",
            sr: "ComeHere_ASR",
            sr: "CommandMode_ASR",
            sr: "MainWakeWord_ASR",
            sr: "ColorGame_Response",
            audio_loc: "ComeHereTracker",
            color_blob_detection: "ColorGameBlobDetector" # Specific for color blob event
        }
        
        # Try to unsubscribe from various services
        for proxy, sub_id in cleanup_proxies.items():
            try:
                # Special handling for ALMemory event subscriptions
                if proxy == color_blob_detection: # Or any other event that uses mem.unsubscribeToEvent
                    mem.unsubscribeToEvent("ALTracker/ColorBlobDetected", sub_id)
                    print("Successfully unsubscribed mem event '{}'.".format(sub_id))
                elif proxy == audio_loc: # Example for AudioSourceLocalization event
                    mem.unsubscribeToEvent("ALAudioSourceLocalization/SoundLocated", sub_id)
                    print("Successfully unsubscribed mem event '{}'.".format(sub_id))
                else: # For typical subscribe/unsubscribe proxies
                    proxy.unsubscribe(sub_id)
                    print("Successfully unsubscribed {} from '{}'.".format(proxy.__class__.__name__, sub_id))
            except RuntimeError:
                pass # Already unsubscribed or not subscribed
            except Exception as e:
                print("Error during final cleanup unsubscribe for '{}': {}".format(sub_id, e))
        
        # Video device requires its own client name for unsubscribe
        try: 
            video_device.unsubscribe(CAMERA_CLIENT_NAME)
            print("Successfully unsubscribed ALVideoDevice from '{}'.".format(CAMERA_CLIENT_NAME))
        except RuntimeError:
            pass
        except Exception as e: 
            print("Error during final video_device.unsubscribe('{}'): {}".format(CAMERA_CLIENT_NAME, e))

        # Ensure robot motors are off
        try:
            motion.setStiffnesses("Body", 0.0) 
            print("Robot stiffness set to 0.0 (rest state).")
        except Exception as e: 
            print("Error during final motion.setStiffnesses(0.0): {}".format(e))
            
        print("Cleanup complete. Exiting program.")