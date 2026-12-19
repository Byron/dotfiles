                    "record" => {
                        // record OUT_DIR DURATION_MS FPS INPUT
                        let mut args = rest.splitn(4, ' ');
                        let out = PathBuf::from(args.next().context("directory")?);
                        let duration = Duration::from_millis(args.next().context("ms")?.parse()?);
                        let fps: u32 = args.next().context("fps")?.parse()?;
                        anyhow::ensure!((1..=120).contains(&fps) && duration <= Duration::from_secs(30));
                        let input = args.next().context("input")?;
                        let (op, arg) = input.split_once(' ').unwrap_or((input, ""));
                        std::fs::create_dir(&out)?;
                        let mut images = vec![cx.update_window(window, |_, w, app| {
                            frame(w, app);
                            w.render_to_image()
                        })??];
                        let mut log = String::from("draw_us,readback_us,image\n");
                        let start = Instant::now();
                        cx.update_window(window, |_, w, app| dispatch(op, arg, w, app))??;
                        let input_us = start.elapsed().as_micros();
                        let step = Duration::from_secs_f64(1.0 / f64::from(fps));
                        let mut deadline = Duration::ZERO;
                        loop {
                            let (draw, pixels) = cx.update_window(window, |_, w, app| {
                                frame(w, app);
                                (start.elapsed(), w.render_to_image())
                            })?;
                            let pixels = pixels?;
                            let read = start.elapsed();
                            if images.last() != Some(&pixels) {
                                anyhow::ensure!(images.len() < 160, "too many unique frames, shorten the take");
                                images.push(pixels);
                            }
                            log.push_str(&format!("{},{},{}\n", draw.as_micros(), read.as_micros(), images.len()-1));
                            if draw >= duration { break; }
                            deadline = (deadline + step).max(start.elapsed() + Duration::from_millis(1));
                            cx.background_executor().timer(deadline.saturating_sub(start.elapsed())).await;
                        }
                        for (i, img) in images.iter().enumerate() {
                            img.save(out.join(format!("{i}.png")))?;
                        }
                        std::fs::write(out.join("frames.csv"), log)?;
                        std::fs::write(out.join("input_us"), input_us.to_string())?;
                        println!("RECORDED {} input_us={} images={}", out.display(), input_us, images.len());
                        Ok(())
                    }
