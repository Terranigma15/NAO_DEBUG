import argparse
import qi
import sys
import time
import naoqi


class mainApp(object):

    def on_human_tracked(self, value):
        # value == [] when no face detected
        if value == []:
            self.get_face = False
        elif not self.get_face:
            self.get_face = True
            self.animation.runTag("yoo-hoo")

        # Avoid long blocking in event callbacks, but this is still allowed
        time.sleep(2)

    def on_last_input(self, value):
        self.last_string = value or ""

        lower_val = self.last_string.lower()

        if lower_val == "":
            return

        elif lower_val == "sit":
            print(value)
            self.posture_service.goToPosture("Sit", 0.5)

        elif lower_val == "stand":
            print(value)
            self.posture_service.goToPosture("Stand", 0.5)

        elif lower_val in ["bye", "goodbye", "see_you", "later"]:
            print(value)
            self.animation.runTag("sad")

        else:
            print(value)

    def __init__(self, app):
        super(mainApp, self).__init__()
        app.start()
        session = app.session

        ### SERVICES ###
        self.mem_service = session.service("ALMemory")
        self.tts = session.service("ALTextToSpeech")
        self.animation = session.service("ALAnimationPlayer")
        self.posture_service = session.service("ALRobotPosture")

        ### EVENT CALLBACKS ###
        self.subscriber = self.mem_service.subscriber("FaceDetected")
        self.subscriber.signal.connect(self.on_human_tracked)

        self.talk_subscriber = self.mem_service.subscriber("Dialog/LastInput")
        self.talk_subscriber.signal.connect(self.on_last_input)

        ### FACE DETECTION ###
        self.face_detect = session.service("ALFaceDetection")
        self.face_detect.subscribe("mainApp")
        self.get_face = False

        ### COMMAND LISTENER ###
        self.dialog_service = session.service("ALDialog")
        self.dialog_service.subscribe("mainApp")
        self.last_string = ""

        # Cleanup if topic left loaded from previous run
        if "Menu" in self.dialog_service.getLoadedTopics("enu"):
            self.dialog_service.unloadTopic("Menu")

        self.dialog_service.setLanguage("English")

        ### DIALOG TOPIC ###
        menu_topic = (
            'topic: ~Menu()\n'
            'language: enu\n'

            'concept:(greet) [hi hello hey howdy]\n'
            'concept:(bye) [bye goodbye see_you later]\n'
            'concept:(thank_you) [thank_you]\n'
            'concept:(sit) [sit]\n'
            'concept:(stand) [stand]\n'
            'concept:(status_check) [how_are_doing how_are_you]\n'

            'dynamic: actions\n'

            'u:(~greet) '
            '^rand["Hi Welcome to T A M U V Aviation Day, I hope you enjoy your time today" '
            '"Hello !" '
            '"destroy all........hu..mans" '
            '"Hey! I am here to assist ,just tell me what you need, although this is an event so all I can do right now is give words of encouragement!"]\n'

            'u:(~thank_you) '
            '^rand["Uhhhh I am just standing here! But I am glad to have helped somewhere somehow!"]\n'

            'u:(~sit) '
            '^rand["Alrighty, going down!"]\n'
            
            'u:(~sit) '
            '^rand["Alrighty, going down!"]\n'

            'u:(~status_check) '
            '^rand["A bit hungry.... wish i had teeth" '
            '"Good!" '
            '"Im doing great!" '
            '"Having a good time human watching!"]\n'
 

            'u:(~bye) '
            '^rand["Good bye, have a great day" '
            '"See you later, take care" '
            '"Bye, hope I helped"]\n'
        )

        self.topic_load = self.dialog_service.loadTopicContent(menu_topic)
        self.dialog_service.activateTopic(self.topic_load)
        self.dialog_service.subscribe("Menu")

    def run(self):
        print("runnin")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            self.dialog_service.unsubscribe("Menu")
            self.dialog_service.deactivateTopic(self.topic_load)
            self.face_detect.unsubscribe("mainApp")
            self.dialog_service.unloadTopic(self.topic_load)
            print("Shutdown complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", default="127.0.0.1",
                        help="Robot IP address. On the robot: use '127.0.0.1'.")
    parser.add_argument("--port", type=int, default=9559,
                        help="Naoqi port number")
    args = parser.parse_args()

    app = qi.Application(["", "--qi-url=tcp://{}:{}".format(args.ip, args.port)])
    main_app = mainApp(app)
    main_app.run()
