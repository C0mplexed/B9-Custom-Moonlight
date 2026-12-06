/* B9 experimental AC3: fixed-size, in-process encoder, no child process.
 * Input from standard Sunshine negotiation is FL FR FC LFE BL BR.
 * This is also the FFmpeg AV_CH_LAYOUT_5POINT1_BACK plane order.
 * Feed one complete raw AC3 access unit to the selected backend.
 */
#include <errno.h>
#include <stdint.h>
#include <libavcodec/avcodec.h>
#include <libavutil/channel_layout.h>
#include <libavutil/error.h>
#include <libavutil/frame.h>

#define B9_AC3_SAMPLES 1536
#define B9_AC3_CHANNELS 6
#define B9_AC3_BYTES 2560

static AVCodecContext *b9_enc;
static AVFrame *b9_frame;
static AVPacket *b9_packet;
static int b9_used;
static int64_t b9_pts;
static unsigned b9_accepted, b9_dropped;

static void b9_ac3_close(void) {
    if (b9_enc)
        commons_log_info("B9-AC3", "Session ended: accepted=%u dropped=%u", b9_accepted, b9_dropped);
    av_packet_free(&b9_packet);
    av_frame_free(&b9_frame);
    avcodec_free_context(&b9_enc);
    b9_used = 0;
    b9_pts = 0;
    b9_accepted = b9_dropped = 0;
}

static bool b9_ac3_open(void) {
    const AVCodec *codec = avcodec_find_encoder_by_name("ac3_fixed");
    if (!codec) return false;
    b9_enc = avcodec_alloc_context3(codec);
    b9_frame = av_frame_alloc();
    b9_packet = av_packet_alloc();
    if (!b9_enc || !b9_frame || !b9_packet) goto fail;
    b9_enc->sample_rate = 48000;
    b9_enc->sample_fmt = AV_SAMPLE_FMT_S32P;
    b9_enc->bit_rate = 640000;
    b9_enc->time_base = (AVRational){1, 48000};
    if (av_channel_layout_from_mask(&b9_enc->ch_layout, AV_CH_LAYOUT_5POINT1_BACK) < 0 ||
        avcodec_open2(b9_enc, codec, NULL) < 0 ||
        b9_enc->frame_size != B9_AC3_SAMPLES) goto fail;
    b9_frame->format = b9_enc->sample_fmt;
    b9_frame->sample_rate = b9_enc->sample_rate;
    b9_frame->nb_samples = B9_AC3_SAMPLES;
    if (av_channel_layout_copy(&b9_frame->ch_layout, &b9_enc->ch_layout) < 0 ||
        av_frame_get_buffer(b9_frame, 0) < 0) goto fail;
    b9_used = 0;
    b9_pts = 0;
    b9_accepted = b9_dropped = 0;
    return true;
fail:
    b9_ac3_close();
    return false;
}

static void b9_ac3_drop(const char *why, int rc) {
    if (++b9_dropped == 1 || b9_dropped % 100 == 0)
        commons_log_warn("B9-AC3", "%s: rc=%d dropped=%u", why, rc, b9_dropped);
}

static void b9_ac3_submit(SS4S_Player *p) {
    b9_frame->pts = b9_pts;
    b9_pts += B9_AC3_SAMPLES;
    int rc = avcodec_send_frame(b9_enc, b9_frame);
    if (rc < 0) {
        b9_ac3_drop("Encoder send failed", rc);
        return;
    }
    while ((rc = avcodec_receive_packet(b9_enc, b9_packet)) == 0) {
        if (b9_packet->size != B9_AC3_BYTES ||
            b9_packet->data[0] != 0x0b || b9_packet->data[1] != 0x77) {
            b9_ac3_drop("Invalid AC3 access unit", b9_packet->size);
        } else {
            SS4S_AudioFeedResult feed = SS4S_PlayerAudioFeed(p, b9_packet->data, (size_t)b9_packet->size);
            if (feed == SS4S_AUDIO_FEED_OK) {
                if (++b9_accepted == 1)
                    commons_log_info("B9-AC3", "First 2560-byte AC3 access unit accepted by %s; ARC output not yet verified", SS4S_GetAudioModuleName());
            } else {
                /* Do not accumulate latency or retry stale audio. */
                b9_ac3_drop("Native audio feed rejected", feed);
            }
        }
        av_packet_unref(b9_packet);
    }
    if (rc != AVERROR(EAGAIN) && rc != AVERROR_EOF)
        b9_ac3_drop("Encoder receive failed", rc);
}

static void b9_ac3_feed(SS4S_Player *p, const int16_t *pcm, int samples) {
    while (samples > 0) {
        if (b9_used == 0 && av_frame_make_writable(b9_frame) < 0) {
            b9_ac3_drop("Frame allocation failed", -1);
            return;
        }
        int n = B9_AC3_SAMPLES - b9_used;
        if (n > samples) n = samples;
        for (int c = 0; c < B9_AC3_CHANNELS; ++c) {
            int32_t *dst = (int32_t *)b9_frame->extended_data[c] + b9_used;
            for (int i = 0; i < n; ++i)
                dst[i] = (int32_t)pcm[i * B9_AC3_CHANNELS + c] * INT32_C(65536);
        }
        b9_used += n;
        pcm += n * B9_AC3_CHANNELS;
        samples -= n;
        if (b9_used == B9_AC3_SAMPLES) {
            b9_ac3_submit(p);
            b9_used = 0;
        }
    }
}
