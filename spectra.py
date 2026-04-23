import numpy as np
from scipy.signal import chirp
import sounddevice as sd
import wave
from cfpack import print, hdfio, stop
from astropy.io import fits
import matplotlib.pyplot as plt
from scipy.io.wavfile import write

def map_value(value,min_value,max_value,min_result,max_result):
    '''maps value (or array of values) from one range to another'''
    result = min_result + (value - min_value)/(max_value-min_value)*(max_result - min_result)
    return result

# write a function to read wavelength and frequencies from fits data
def read_fits(data, loop=False, map=False, round=False, name='heh'):
    '''reads wavelength and intensity from fits file'''
    if loop==False:
        if name=='VIS':
            wavelengths = data[1].data*1e-10
            frequencies = 3e8/wavelengths
            intensity = data[0].data
        else:
            wavelengths = data[0]*1e-10
            frequencies = 3e8/wavelengths
            intensity = data[1]
        # remove nan values from frequency data
        frequencies = frequencies[~np.isnan(intensity)]
        # remove nan values from intensity data
        intensity = intensity[~np.isnan(intensity)]
        if map:
            frequencies = map_value(frequencies, frequencies.min(), frequencies.max(), 100, 500)
            intensity = map_value(intensity, np.min(intensity), np.max(intensity), 0, 1)
            intensity = intensity-intensity.mean()
            # round intensity_data to the nearest 5 hundreths
            intensity_data_sound = np.round(intensity,2)
            # make all negative values zero
            intensity_data_sound[intensity_data_sound<0] = 0
            if round: return frequencies, intensity_data_sound
            else: return frequencies, intensity
        else:
            return frequencies, intensity
    else:
        wavelengths = np.zeros(len(data))
        intensity = np.zeros(len(data))
        for i in range(len(data)):
            wavelengths[i] = data[i][0]*1e-10
            intensity[i] = data[i][1]
        frequencies = 3e8/wavelengths
        # remove nan values from frequency data
        frequencies = frequencies[~np.isnan(intensity)]
        # remove nan values from intensity data
        intensity = intensity[~np.isnan(intensity)]
        if map:
            frequencies = map_value(frequencies, frequencies.min(), frequencies.max(), 100, 500)
            intensity = map_value(intensity, np.min(intensity), np.max(intensity), 0, 1)
            intensity = intensity-intensity.mean()
            # round intensity_data to the nearest 5 hundreths
            intensity_data_sound = np.round(intensity,2)
            # make all negative values zero
            intensity_data_sound[intensity_data_sound<0] = 0
            if round: return frequencies, intensity_data_sound
            else: return frequencies, intensity
        else:
            return frequencies, intensity
        
def subplot_maker(data, title="Something", loop="something", name="heh"):
    scale = 0.5
    plt.figure(figsize=(35*scale,20*scale))
    # create a subplot with three rows with data from all arguments in read_fits() being false, map being True, and round being True
    x, y = read_fits(data, loop=loop, map=False, round=False, name=name)
    plt.subplot(3,1,1)
    plt.plot(x, y)
    plt.xlabel("frequency (Hz)")
    plt.ylabel("intensity")
    plt.title("Original Data")

    # create a subplot with three rows with data from all arguments in read_fits() being false, map being True, and round being False
    x, y = read_fits(data, loop=loop, map=True, round=False, name=name)
    plt.subplot(3,1,2)
    plt.plot(x, y)
    plt.xlabel("frequency (Hz)")
    plt.ylabel("intensity")
    plt.title("Mapped Data")
    # create a subplot with three rows with data from all arguments in read_fits() being true, map being True, and round being True
    x, y = read_fits(data, loop=loop, map=True, round=True, name=name)
    plt.subplot(3,1,3)
    plt.plot(x, y)
    plt.xlabel("frequency (Hz)")
    plt.ylabel("intensity")
    plt.title("Data converted to music")
    plt.suptitle(title)
    plt.tight_layout()
    plt.show()

# read fits file from data directory spectral data
if __name__ == '__main__':
    datapath = "/Users/hilays79/RSAA/sonification/data/"
    path_NIR = "/Users/hilays79/RSAA/sonification/data/Spectral_Data/NIR/TSpec/"
    path_VIS = "/Users/hilays79/RSAA/sonification/data/Spectral_Data/VIS/WiFeS/"
    path_proc = "/Users/hilays79/RSAA/sonification/data/Spectral_Data/Post-Processed/"
    data_NIR = fits.getdata(path_NIR+'J014742-030248.fits')
    data_VIS = fits.open(path_VIS+'J014742-030248.fits')
    data_proc = fits.getdata(path_proc+'J014742-030248.fits')

    # subplot_maker(data_VIS, title="VIS Data", loop=False, name='VIS')
    
    # %% VIS data
    # read data using read_fits() function
    frequency_data, intensity_data = read_fits(data_VIS, loop=False, map=True, round=True, name='VIS')
    sample_rate = 100000  # Sample rate in Hz
    duration = 10  # Duration of the audio in seconds

    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_samples = np.zeros_like(t, dtype=np.float32)

    for intensity, frequency in zip(intensity_data, frequency_data):
        audio_samples += intensity * np.sin(2 * np.pi * frequency * t)

    # Normalize the audio samples
    audio_samples /= np.max(np.abs(audio_samples))

    # Save the audio as wav file in the same format as below
    audio_samples = (audio_samples * 32767).astype(np.int16)
    write("data/VIS_audio_{}.wav".format(duration), sample_rate, audio_samples)

# %% NIR data

    # do everything after reading data for NIR without comments
    frequency_data, intensity_data = read_fits(data_NIR, loop=False, map=True, round=True)
    sample_rate = 100000  # Sample rate in Hz
    duration = 10  # Duration of the audio in seconds

    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_samples = np.zeros_like(t, dtype=np.float32)
    audio_samples_a = np.zeros_like(t, dtype=np.float32)

    for intensity, frequency in zip(intensity_data, frequency_data):
        audio_samples += intensity * np.sin(2 * np.pi * frequency * t)

    # Normalize the audio samples
    audio_samples /= np.max(np.abs(audio_samples))
    audio_samples_a /= np.max(np.abs(audio_samples_a))

    # Save the audio as wav file in the same format as below
    audio_samples = (audio_samples * 32767).astype(np.int16)
    write("data/NIR_audio_{}.wav".format(duration), sample_rate, audio_samples)

# %% Post-processed data

    # do everything after reading data for NIR without comments
    frequency_data, intensity_data = read_fits(data_proc, loop=True, map=True, round=True)
    sample_rate = 100000  # Sample rate in Hz
    duration = 10  # Duration of the audio in seconds

    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_samples = np.zeros_like(t, dtype=np.float32)
    audio_samples_a = np.zeros_like(t, dtype=np.float32)

    for intensity, frequency in zip(intensity_data, frequency_data):
        audio_samples += intensity * np.sin(2 * np.pi * frequency * t)

    # Normalize the audio samples
    audio_samples /= np.max(np.abs(audio_samples))
    audio_samples_a /= np.max(np.abs(audio_samples_a))

    # Save the audio as wav file in the same format as below
    audio_samples = (audio_samples * 32767).astype(np.int16)
    write("data/proc_audio_{}.wav".format(duration), sample_rate, audio_samples)