
#!/usr/bin/env python
from ament_index_python.packages import get_package_share_directory
from sys import byteorder
import sys
from array import array
from struct import pack
import os

import pyaudio
import wave
import audioop

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


THRESHOLD = 500
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16


class RecordingPublisher(Node):
    def __init__(self):
        super().__init__('recording_publisher')

        # Publish the recorded audio file path.
        self.publisher_ = self.create_publisher(
            String, 'recording', 10)

        self.listening = False

        # Check once per second.
        self.create_timer(1, self.listen)

    def listen(self):
        # Prevent multiple recording sessions.
        if self.listening:
            return
        else:
            self.listening = True

        # Get the directory where recordings are stored.
        audio_path = get_package_share_directory('aisd_hearing')
        audio_path = audio_path + "/recordings"

        device = find_device(sys.argv)
        rate = 16000

        while 1:
            # Use the current timestamp as a unique file name.
            current_time = str(self.get_clock().now().nanoseconds)
            audio_file = "{}/{}.wav".format(
                audio_path, current_time)

            try:
                record_to_file(
                    audio_file, rate=rate, device=device)
            except Exception:
                print("Error recording audio. Check your audio device index.")
                sys.exit(1)

            # Publish the path of the recorded WAV file.
            msg = String()
            msg.data = audio_file
            self.publisher_.publish(msg)


# The following six audio functions are adapted from
# unr_deepspeech_client.py.
# See unr_deepspeech_LICENSE for the BSD 3-Clause License.


def is_silent(snd_data):
    """Return True if the audio is below the threshold."""
    return max(snd_data) < THRESHOLD


def normalize(snd_data):
    """Normalize the volume of the recorded audio."""
    MAXIMUM = 16384
    times = float(MAXIMUM) / max(abs(i) for i in snd_data)

    r = array('h')

    for i in snd_data:
        r.append(int(i * times))

    return r


def trim(snd_data):
    """Remove silence from the beginning and end of audio."""

    def _trim(snd_data):
        snd_started = False
        r = array('h')

        for i in snd_data:
            if not snd_started and abs(i) > THRESHOLD:
                snd_started = True
                r.append(i)

            elif snd_started:
                r.append(i)

        return r

    # Trim silence from the beginning.
    snd_data = _trim(snd_data)

    # Reverse the audio to trim silence from the end.
    snd_data.reverse()
    snd_data = _trim(snd_data)
    snd_data.reverse()

    return snd_data


def add_silence(snd_data, seconds, rate):
    """Add silence to both ends of the recorded audio."""

    r = array('h', [0 for i in range(int(seconds * rate))])
    r.extend(snd_data)
    r.extend([0 for i in range(int(seconds * rate))])

    return r


def record(rate, device):
    """Record audio from the microphone and process it."""

    p = pyaudio.PyAudio()

    # Open an audio stream using the selected input device.
    stream = p.open(
        format=FORMAT,
        channels=1,
        rate=rate,
        input=True,
        output=True,
        frames_per_buffer=CHUNK_SIZE,
        input_device_index=device
    )

    num_silent = 0
    snd_started = False

    r = array('h')

    while 1:
        # Read a chunk of audio samples.
        snd_data = array(
            'h',
            stream.read(
                CHUNK_SIZE,
                exception_on_overflow=False
            )
        )

        if byteorder == 'big':
            snd_data.byteswap()

        r.extend(snd_data)

        # Determine whether speech has started.
        silent = is_silent(snd_data)

        if silent and snd_started:
            num_silent += 1
        elif not silent and not snd_started:
            snd_started = True

        # Stop recording after enough silent chunks.
        if snd_started and num_silent > 30:
            break

    sample_width = p.get_sample_size(FORMAT)

    # Release audio resources.
    stream.stop_stream()
    stream.close()
    p.terminate()

    # Process the recorded audio.
    r = normalize(r)
    r = trim(r)
    r = add_silence(r, 0.5, rate)

    return sample_width, r


def record_to_file(path, rate, device):
    """Record audio and save it as a WAV file."""

    sample_width, data = record(rate, device)

    # Convert the audio to a sample rate of 16000 Hz.
    if rate != 16000:
        data_16GHz = audioop.ratecv(
            data, sample_width, 1, rate, 16000, None
        )[0]
    else:
        data_16GHz = pack('<' + ('h' * len(data)), *data)

    # Create and configure the WAV file.
    wf = wave.open(path, 'wb')
    wf.setnchannels(1)
    wf.setsampwidth(sample_width)
    wf.setframerate(16000)
    wf.writeframes(data_16GHz)
    wf.close()


def find_device(args):
    # Find the available audio input devices.
    p = pyaudio.PyAudio()
    info = p.get_host_api_info_by_index(0)
    numdevices = info.get('deviceCount')

    device = -1

    if len(args) > 1 and args[1] != "--ros-args":
        if args[1] == "-1":
            print("\nListing audio devices and exiting: ")

            # Print audio devices.
            # Ref: https://stackoverflow.com/a/39677871
            for i in range(0, numdevices):
                if (p.get_device_info_by_host_api_device_index(
                        0, i).get('maxInputChannels')) > 0:
                    print(
                        "Input Device id ", i, " - ",
                        p.get_device_info_by_host_api_device_index(
                            0, i).get('name')
                    )
            sys.exit(0)

        else:
            try:
                device = int(args[1])

            except ValueError:
                print("Invalid audio device id.")
                print("usage: ros2 run aisd_hearing recording_publisher [audio_device_index]")
                sys.exit(1)

    elif len(args) == 1 or (
            len(args) > 1 and args[1] == "--ros-args"):

        # Search for the default audio input device.
        for i in range(0, numdevices):
            if (p.get_device_info_by_host_api_device_index(
                    0, i).get('maxInputChannels')) > 0:

                if p.get_device_info_by_host_api_device_index(
                        0, i).get('name') == 'default':

                    device = i
                    print("Using device {}".format(i))
                    break

        if device == -1:
            print("Unable to find default device. Here are the available audio devices: ")

            for i in range(0, numdevices):
                if (p.get_device_info_by_host_api_device_index(
                        0, i).get('maxInputChannels')) > 0:

                    print(
                        "Input Device id ", i, " - ",
                        p.get_device_info_by_host_api_device_index(
                            0, i).get('name')
                    )

            sys.exit(1)

    else:
        print("usage: ros2 run aisd_hearing recording_publisher [audio_device_index]")
        sys.exit(1)

    return device


def main(args=None):
    # Initialize ROS 2.
    rclpy.init(args=args)

    # Create the RecordingPublisher node.
    recording_publisher = RecordingPublisher()

    # Keep the node running.
    rclpy.spin(recording_publisher)

    # Release resources and shut down ROS 2.
    recording_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
