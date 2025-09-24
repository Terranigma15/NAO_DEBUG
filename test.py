import argparse
import qi
import sys
import time

def main(session):
    dialog_service = session.service("ALDialog")
    mem_service = session.service("ALMemory")
    if "Menu" in dialog_service.getLoadedTopics("enu"):
        dialog_service.unloadTopic("Menu")
    dialog_service.setLanguage("English")

    menu_topic = (
    'topic: ~Menu()\n'
    'language: enu\n'

    'concept:(greet) [hi hello hey howdy]\n'
    'concept:(bye) [bye goodbye see_you later]\n'
    'concept:(task_prompting) [question questions stand sit]\n'
    'concept:() [question questions stand sit]\n'


    'dynamic: actions\n'

    'u:(~greet) '
    '^rand["Hi Welcome to UHV , How can I help you today" '
    '"Hello there What would you like to do" '
    '"Hey! I am here to assist just tell me what you need"]\n'
    'u:(~bye) '
    '^rand["Good bye Have a great day" '
    '"See you later take care" '
    '"Bye hope I helped"]\n'
)

    faq_topic = (
        'topic: ~FAQ()\n'
        'language: enu \n'
        
        'proposal: Ill try to answer questions you have to the best of whoever programmed me abilities\n'
        'concept:(greet) [hi hello hey howdy]\n'
        'concept:(bye) [bye goodbye see_you later]\n'
        'concept:(task_prompting) [question questions stand sit]\n'
        'concept:() [question questions stand sit]\n'
       


    )

                  
    topic_load = dialog_service.loadTopicContent(menu_topic)
    dialog_service.activateTopic(topic_load)
    dialog_service.subscribe("Menu")
    time.sleep(1)
    def on_input(value):
        print("User said:", value)

    last_input_sub = mem_service.subscriber("$Dialog/LastInput")
    last_input_sub.signal.connect(on_input)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        dialog_service.unsubscribe("Menu")
        dialog_service.deactivateTopic(topic_load)
        dialog_service.unloadTopic(topic_load)
        print("Shutdown complete.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", default="10.8.73.25",
                        help="Robot IP address. On robot: use '127.0.0.1'.")
    parser.add_argument("--port", type=int, default=9559,
                        help="Naoqi port number")
    args = parser.parse_args()

    # Let qi.Application create the session and connect
    app = qi.Application(["", "--qi-url=tcp://{}:{}".format(args.ip, args.port)])
    app.start()
    main(app.session)
    app.stop()
