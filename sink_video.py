import cv2
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import find_peaks
from audiolazy import str2midi
from midiutil import MIDIFile
from cfpack import stop
from scipy.signal import chirp
import sounddevice as sd
import wave
from scipy.io.wavfile import write

def map_value(value,min_value,max_value,min_result,max_result):
    '''maps value (or array of values) from one range to another'''
    result = min_result + (value - min_value)/(max_value-min_value)*(max_result - min_result)
    return result

if __name__ == '__main__':
    path = "/Users/hilays79/RSAA/sonification/data/"
    video_capture_bg = cv2.VideoCapture(path+"dens_sink.mp4")
    video_capture_fg = cv2.VideoCapture(path+"temp_sink.mp4")

    note_names = ['C2', 'D2', 'E2', 'F#2', 'G2', 'A2', 'B2',
                'C3', 'D3', 'E3', 'F#3', 'G3', 'A3', 'B3',
                'C4', 'D4', 'E4', 'F#4', 'G4', 'A4', 'B4',
                'C5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5', 
                'C6', 'D6', 'E6', 'F#6', 'G6', 'A6', 'B6']

    vel_min,vel_max = 35,127   #minimum and maximum note velocity

    # read the pixel data frame by frame from both videos
    # and store it in a list
    pixel_data_bg = []
    pixel_data_fg = []
    while True:
        ret_bg, frame_bg = video_capture_bg.read()
        ret_fg, frame_fg = video_capture_fg.read()
        if ret_bg == False or ret_fg == False:
            break
        pixel_data_bg.append(frame_bg)
        pixel_data_fg.append(frame_fg)

    # loop through the list of pixel data and perform the operations below
    # on each frame and store it in three different lists
    mean_bg_list = []
    mean_fg_red_list = []
    mean_fg_sink_list = []
    for i in range(len(pixel_data_bg)):
        frame_bg = pixel_data_bg[i]
        frame_fg = pixel_data_fg[i]
        # take mean according to operations below
        mean_bg_list.append(frame_bg.mean(axis=(1, 2)))
        mean_fg_red_list.append(frame_fg.mean(axis=1)[:, 2])
        mean_fg_sink_list.append(np.mean([frame_fg.mean(axis=1)[:, 0], frame_fg.mean(axis=1)[:, 1]], axis=0))

    fps = 24
    duration_sec = len(pixel_data_bg)/fps
    t_data = np.arange(0, duration_sec, 1/fps)


    ind = len(pixel_data_bg)-1
    frame_mid_bg = pixel_data_bg[ind]
    # take mean of all elements along axis 1 and axis 3
    mean_bg = frame_mid_bg.mean(axis=(1, 2))
    
    ## Make list of MIDI numbers of chosen notes for mapping
    note_midis = [str2midi(n) for n in note_names] #make a list of midi note numbers
    n_notes = len(note_midis)
    note_midis = np.array(note_midis)
    

    # identify the peaks in the mean_fg_sink array
    # and plot the peaks on the same plot as above
    # while excluding the noisy peaks
    bpm = 60
    my_midi_file_left = MIDIFile(1) #one track
    my_midi_file_left.addTempo(track=0, time=0, tempo=bpm)
    my_midi_file_right = MIDIFile(2) #one track
    my_midi_file_right.addTempo(track=1, time=0, tempo=bpm)
    midi_data_left = []; midi_data_right = []
    for i in range(len(pixel_data_fg)):
        frame_mid_fg = pixel_data_fg[i]
        mean_fg_red = frame_mid_fg.mean(axis=1)[:, 2]
        mean_fg_sink = np.mean([frame_mid_fg.mean(axis=1)[:, 0], frame_mid_fg.mean(axis=1)[:, 1]], axis=0)
        mean_fg_sink = map_value(mean_fg_sink, min(mean_fg_sink), max(mean_fg_sink), 0, 1)
        pixels = np.arange(len(mean_fg_sink))
        if i>600:
            peakx, _ = find_peaks(mean_fg_sink, height=0.13, distance=7, threshold=0.0)
            # find all peakx values smaller than len(mean_fg_sink)/2
            peakx_left = peakx[peakx<len(mean_fg_sink)/2]
            # find all peakx values greater than len(mean_fg_sink)/2
            peakx_right = peakx[peakx>=len(mean_fg_sink)/2]
            # extract peaky values
            peaky_left = mean_fg_sink[peakx_left]; peaky_right = mean_fg_sink[peakx_right]
            if i%100==0:
                plt.figure()
                plt.plot(pixels, mean_fg_sink)
                plt.scatter(peakx_left, peaky_left)
                plt.scatter(peakx_right, peaky_right)
                plt.show()
            if len(peakx_left)==0 and len(peakx_right)==0: 
                my_midi_file_left.addNote(track=0, channel=0, pitch=50, time=t_data[i], duration=1/fps, volume=50)
                my_midi_file_right.addNote(track=1, channel=0, pitch=50, time=t_data[i], duration=1/fps, volume=50)
            elif len(peakx_left)==0 and len(peakx_right)!=0:
                note_index = map_value(peakx_right, np.min(pixels), np.max(pixels), 0, n_notes-1).astype("int")
                midi_data_right = note_midis[note_index]
                volume_data_right = map_value(peaky_right, np.min(mean_fg_sink), np.max(mean_fg_sink), vel_min, vel_max).astype("int")
                for n in range(len(midi_data_right)):
                    my_midi_file_right.addNote(track=1, channel=0, pitch=midi_data_right[n], time=t_data[i] , duration=1/fps, volume=volume_data_right[n])
                
            elif len(peakx_left)!=0 and len(peakx_right)==0:
                note_index = map_value(peakx_left, np.min(pixels), np.max(pixels), 0, n_notes-1).astype("int")
                midi_data_left = note_midis[note_index]
                volume_data_left = map_value(peaky_left, np.min(mean_fg_sink), np.max(mean_fg_sink), vel_min, vel_max).astype("int")
                for n in range(len(midi_data_left)):
                    my_midi_file_left.addNote(track=0, channel=0, pitch=midi_data_left[n], time=t_data[i] , duration=1/fps, volume=volume_data_left[n])
            else:
                note_index = map_value(peakx_right, np.min(pixels), np.max(pixels), 0, n_notes-1).astype("int")
                midi_data_right = note_midis[note_index]
                volume_data_right = map_value(peaky_right, np.min(mean_fg_sink), np.max(mean_fg_sink), vel_min, vel_max).astype("int")
                for n in range(len(midi_data_right)):
                    my_midi_file_right.addNote(track=1, channel=0, pitch=midi_data_right[n], time=t_data[i] , duration=1/fps, volume=volume_data_right[n])

                note_index = map_value(peakx_left, np.min(pixels), np.max(pixels), 0, n_notes-1).astype("int")
                midi_data_left = note_midis[note_index]
                volume_data_left = map_value(peaky_left, np.min(mean_fg_sink), np.max(mean_fg_sink), vel_min, vel_max).astype("int")
                for n in range(len(midi_data_left)):
                    my_midi_file_left.addNote(track=0, channel=0, pitch=midi_data_left[n], time=t_data[i] , duration=1/fps, volume=volume_data_left[n])

        else:
            my_midi_file_left.addNote(track=0, channel=0, pitch=50, time=t_data[i], duration=1/fps, volume=50)
            my_midi_file_right.addNote(track=1, channel=0, pitch=50, time=t_data[i], duration=1/fps, volume=50)
        # make a plot of the peaks with the data every 100 frames

    with open(path + 'sink_left.mid', "wb") as f:
        my_midi_file_left.writeFile(f)
    
    with open(path + 'sink_right.mid', "wb") as f:
        my_midi_file_right.writeFile(f)


    # now create midi notes for the red fg channel by binning the data in n_notes bins
    # and mapping the bins to the midi notes
    # and then mapping the data to the velocity

    # ## Map y-axis data to MIDI notes and velocity
    my_midi_file_jet = MIDIFile(1) #one track
    midi_data = []
    vel_data = []
    for i in range(len(pixel_data_fg)):
        frame_mid_fg = pixel_data_fg[i]
        mean_fg_red = frame_mid_fg.mean(axis=1)[:, 2]
        mean_fg_red = map_value(mean_fg_red, min(mean_fg_red), max(mean_fg_red), 0, 1)
        pixel = np.arange(len(mean_fg_red))

        # bin pixel data in n_notes bins
        bin_size = len(pixel)//n_notes
        mean_fg_red_binned = np.zeros(n_notes)
        for j in range(n_notes):
            mean_fg_red_binned[j] = np.mean(mean_fg_red[j*bin_size:(j+1)*bin_size])
        mean_fg_red_binned = np.array(mean_fg_red_binned)
        # make all points below 0.2 0
        mean_fg_red_binned[mean_fg_red_binned<0.2] = 0
        # make x-axis note_midis
        midi_notes = note_midis[np.arange(n_notes)]
        volume_data = map_value(mean_fg_red_binned, np.min(mean_fg_red_binned), np.max(mean_fg_red_binned), 0, vel_max).astype("int")
        # add midi_notes to my_midi_file_jet with velocity as mean_fg_red_binned
        if i<610: my_midi_file_jet.addNote(track=0, channel=0, pitch=50, time=t_data[i], duration=1/fps, volume=10)
        else:
            for j in range(n_notes):
                my_midi_file_jet.addNote(track=0, channel=0, pitch=midi_notes[j], time=t_data[i], duration=1/fps, volume=volume_data[j])

    with open(path + 'sink_jet.mid', "wb") as f:
        my_midi_file_jet.writeFile(f)

    # writing an audio signal now from mean_bg_list in a loop

    for i in range(len(mean_bg_list)):
        # print i every 100 elements
        if i%100==0: print(i)
        sample_rate = 44100
        t = np.linspace(0, 1/fps, int(sample_rate * 1/fps), endpoint=False)
        audio_samples = np.zeros_like(t, dtype=np.float32)
        # normalize mean_bg_list
        mean_bg = mean_bg_list[i]
        pixel = np.arange(len(mean_bg))
        # map pixel as frequencies withing 100 and 500
        frequency_data = map_value(pixel, np.min(pixel), np.max(pixel), 100, 500)
        # map mean_bg as intensity
        intensity_data = map_value(mean_bg, np.min(mean_bg), np.max(mean_bg), 0, 1)
        # make audio samples
        for intensity, frequency in zip(intensity_data, frequency_data):
            audio_samples += intensity * np.sin(2 * np.pi * frequency * t)

        # Normalize the audio samples
        audio_samples /= np.max(np.abs(audio_samples))

        # Save the audio as wav file in the same format as below
        audio_samples = (audio_samples * 32767).astype(np.int16)

        # concatenate audio samples in a single axis array
        if i==0: audio_samples_all = audio_samples
        else: audio_samples_all = np.concatenate((audio_samples_all, audio_samples), axis=0)

    write("data/sink_bg.wav", sample_rate, audio_samples_all)
        








