[38;5;3mModified regular file src/thinkflow/capture/voice/common.py:[39m
    ...
[38;5;1m 154[39m [38;5;2m 154[39m:         capture_method: str,
[38;5;1m 155[39m [38;5;2m 155[39m:         **additional_metadata
[38;5;1m 156[39m [38;5;2m 156[39m:     ) -> Dict[str, Any]:
[38;5;1m 157[39m [38;5;2m 157[39m:         """Create standardized metadata for transcription results[4m[38;5;2m.[24m[39m"""
     [38;5;2m 158[39m: [4m[38;5;2m        result = result or {}[24m[39m
     [38;5;2m 159[39m: [4m[38;5;2m        [24m[39m
[38;5;1m 158[39m [38;5;2m 160[39m:         metadata = {
[38;5;1m 159[39m [38;5;2m 161[39m:             "capture_method": capture_method,
[38;5;1m 160[39m [38;5;2m 162[39m:             "[4m[38;5;1mtranscription_time[38;5;2mprocessing_time[24m[39m": result.get("processing_time", result.get("transcription_time", 0[4m[38;5;2m.0[24m[39m))[4m[38;5;2m or 0.0[24m[39m,
[38;5;1m 161[39m [38;5;2m 163[39m:             "speed_ratio": result.get("speed_ratio", 0[4m[38;5;2m.0[24m[39m)[4m[38;5;2m or 0.0[24m[39m,
[38;5;1m 162[39m [38;5;2m 164[39m:             "language": result.get("language", "unknown")[4m[38;5;2m or "unknown"[24m[39m,
[38;5;1m 163[39m [38;5;2m 165[39m:             "language_confidence": result.get("language_probability", result.get("confidence", 0[4m[38;5;2m.0[24m[39m))[4m[38;5;2m or 0.0[24m[39m,
[38;5;1m 164[39m [38;5;2m 166[39m:             "model_used": result.get("model", result.get("model_name", "unknown"))[4m[38;5;2m or "unknown"[24m[39m,
[38;5;1m 165[39m [38;5;2m 167[39m:             "device_used": result.get("device", "unknown")[4m[38;5;2m or "unknown"[24m[39m,
[38;5;1m 166[39m [38;5;2m 168[39m:             "audio_duration": result.get("duration", 0[4m[38;5;2m.0[24m[39m)[4m[38;5;2m or 0.0[24m[39m,
[38;5;1m 167[39m [38;5;2m 169[39m:         }
[38;5;1m 168[39m [38;5;2m 170[39m:         
[38;5;1m 169[39m     : [4m[38;5;1m        # Add any additional metadata[24m[39m
[38;5;1m 170[39m [38;5;2m 171[39m:         metadata.update(additional_metadata)
[38;5;1m 171[39m     : [4m[38;5;1m        [24m[39m
[38;5;1m 172[39m [38;5;2m 172[39m:         return metadata
[38;5;1m 173[39m [38;5;2m 173[39m:     
[38;5;1m 174[39m [38;5;2m 174[39m:     def get_model_info(self) -> Dict[str, Any]:
    ...
[38;5;3mModified regular file src/thinkflow/capture/voice/live.py:[39m
    ...
[38;5;1m 283[39m [38;5;2m 283[39m:             
[38;5;1m 284[39m [38;5;2m 284[39m:             self._show_live_success_summary(console, metadata)
[38;5;1m 285[39m [38;5;2m 285[39m:             
[38;5;1m 286[39m [38;5;2m 286[39m:             return self._create_success_result(thought[4m[38;5;2m=thought[24m[39m, [4m[38;5;2mmetadata=[24m[39mmetadata)
[38;5;1m 287[39m [38;5;2m 287[39m:             
[38;5;1m 288[39m [38;5;2m 288[39m:         except Exception as e:
[38;5;1m 289[39m [38;5;2m 289[39m:             return self._create_error_result(f"Final processing failed: {e}")
    ...
[38;5;3mModified regular file src/thinkflow/cli/voice_commands.py:[39m
    ...
[38;5;1m 286[39m [38;5;2m 286[39m:         
[38;5;1m 287[39m [38;5;2m 287[39m:         voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
[38;5;1m 288[39m [38;5;2m 288[39m:         
[38;5;1m 289[39m [38;5;2m 289[39m:         [4m[38;5;1m# Process with daemon fallback[24m[39m
[38;5;1m 290[39m [38;5;2m 289[39m: [4m[38;5;1m        [24m[39mresult = await [4m[38;5;1m_process_voice_with_daemon_fallback([24m[39m
[38;5;1m 291[39m [38;5;2m 289[39m: [4m[38;5;1m            [24m[39mvoice_provider[4m[38;5;1m, max_duration, language, "live"[38;5;2m.capture_live([24m[39m
[38;5;1m 291[39m [38;5;2m 290[39m: [4m[38;5;2m            max_duration=max_duration[24m[39m,
[38;5;1m 292[39m [38;5;2m 291[39m:             silence_timeout=silence_timeout,[4m[38;5;2m[24m[39m
[38;5;1m 292[39m [38;5;2m 292[39m: [4m[38;5;2m           [24m[39m chunk_duration=chunk_duration[4m[38;5;2m,[24m[39m
[38;5;1m 292[39m [38;5;2m 293[39m: [4m[38;5;2m            language=language[24m[39m
[38;5;1m 293[39m [38;5;2m 294[39m:         )
[38;5;1m 294[39m [38;5;2m 295[39m:         
[38;5;1m 295[39m [38;5;2m 296[39m:         if result[4m[38;5;1m:[24m[39m
[38;5;1m 296[39m [38;5;2m 296[39m: [4m[38;5;1m            # The live capture provider now handles its own success message[24m[39m and [4m[38;5;1msaving[38;5;2mresult[24m[39m.[4m[38;5;2msuccess:[24m[39m
[38;5;1m 297[39m [38;5;2m 297[39m:             [4m[38;5;1mpass[38;5;2m_save_voice_result(result)[24m[39m
[38;5;1m 298[39m [38;5;2m 298[39m:         
[38;5;1m 299[39m [38;5;2m 299[39m:     except ImportError as e:
[38;5;1m 300[39m [38;5;2m 300[39m:         console.print(f"[red]Missing dependencies: {e}[/red]")
[38;5;1m 301[39m [38;5;2m 301[39m:         console.print("[yellow]Install with: uv add faster-whisper pyaudio numpy[/yellow]")
[38;5;1m 302[39m [38;5;2m 302[39m:     except Exception as e:
[38;5;1m 303[39m [38;5;2m 303[39m:         console.print(f"[red]Live voice capture failed: {e}[4m[38;5;1m[/red][24m[39m")
[38;5;1m 304[39m [38;5;2m 304[39m: 
[38;5;1m 305[39m [38;5;2m 305[39m: 
[38;5;1m 306[39m [38;5;2m 306[39m: def live_command(
    ...
