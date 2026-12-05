# B9 pipeline evidence

Owner ran strings on /usr/lib/libpf-1.0.so.1.0.0. Relevant entries (selected, not full output):

    option.bufferControl
    option.bufferControl.bufferingMaxTime
    option.bufferControl.bufferingMinTime
    option.bufferControl.preBufferTime
    option.bufferControl.userBufferCtrl
    option.externalStreamingInfo.audioSync
    option.externalStreamingInfo.bufferingCtrInfo.preBufferByte
    option.externalStreamingInfo.bufferingCtrInfo.qBufferLevelAudio
    option.externalStreamingInfo.bufferingCtrInfo.qBufferLevelVideo
    option.externalStreamingInfo.bufferingCtrInfo.srcBufferLevelAudio.minimum
    option.externalStreamingInfo.bufferingCtrInfo.srcBufferLevelAudio.maximum
    option.externalStreamingInfo.bufferingCtrInfo.srcBufferLevelVideo.minimum
    option.externalStreamingInfo.bufferingCtrInfo.srcBufferLevelVideo.maximum
    option.externalStreamingInfo.contents.esInfo.pauseAtDecodeTime
    option.externalStreamingInfo.contents.esInfo.ptsToDecode
    option.externalStreamingInfo.contents.esInfo.videoFpsScale
    option.externalStreamingInfo.contents.esInfo.videoFpsValue
    option.externalStreamingInfo.contents.esInfo.videoHeight
    option.externalStreamingInfo.contents.esInfo.videoWidth
    option.externalStreamingInfo.contents.codec.audio
    option.externalStreamingInfo.contents.codec.video
    option.externalStreamingInfo.contents.ac3PlusInfo.channels
    option.externalStreamingInfo.contents.ac3PlusInfo.frequency
    option.externalStreamingInfo.contents.opusInfo.channels
    option.externalStreamingInfo.contents.opusInfo.sampleRate
    option.externalStreamingInfo.contents.opusInfo.streamHeader
    option.externalStreamingInfo.contents.pcmInfo.bitsPerSample
    option.externalStreamingInfo.contents.pcmInfo.channelMode
    option.externalStreamingInfo.contents.pcmInfo.format
    option.externalStreamingInfo.contents.pcmInfo.layout
    option.externalStreamingInfo.contents.pcmInfo.sampleRate
    option.lipsyncOffset
    option.timeStampMode

Names only; supported values, semantics, units and effects on B9 are not established. Do not assume DolbyHdrInfo implies support for arbitrary Dolby Vision profiles. NDL HEVC/HDR on webOS 4 remains experimental.

Installed app location: /media/developer/apps/usr/palm/applications/com.b9custom.moonlight
Relevant SMP library: lib/ss4s-smp-webos4.so.
