extends SceneTree
## Standalone graphical diagnostic for RC2 perspective far-plane occlusion.
## --expect-rc2-bug confirms the stock regression; --expect-fixed gates a patch.
func _initialize():run.call_deferred()
func run():
	assert(DisplayServer.get_name() != "headless", "Requires an actual renderer")
	var output := ""
	var expect_bug := "--expect-rc2-bug" in OS.get_cmdline_user_args()
	var expect_fixed := "--expect-fixed" in OS.get_cmdline_user_args()
	assert(not (expect_bug and expect_fixed))
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--output-dir="): output = argument.trim_prefix("--output-dir=")
	if not output.is_empty():
		assert(output.is_absolute_path() and DirAccess.make_dir_recursive_absolute(output) == OK)
	root.mode=Window.MODE_WINDOWED
	root.borderless=true
	root.size=Vector2i(640,400)
	root.msaa_3d=Viewport.MSAA_DISABLED
	var camera:=Camera3D.new()
	root.add_child(camera)
	camera.current=true
	camera.fov=58
	camera.far=20
	camera.size=22
	for data in [[Vector3(13,0,-19),Color.RED],[Vector3(0,0,-10),Color.GREEN]]:
		var part:=MeshInstance3D.new()
		part.mesh=BoxMesh.new()
		part.mesh.size=Vector3(2,2,1)
		part.position=data[0]
		var finish:=StandardMaterial3D.new()
		finish.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		finish.albedo_color=data[1]
		part.material_override=finish
		root.add_child(part)
	var occluder:=OccluderInstance3D.new()
	occluder.occluder=BoxOccluder3D.new()
	occluder.position=Vector3(0,0,10)
	root.add_child(occluder)
	for projection in [Camera3D.PROJECTION_PERSPECTIVE,Camera3D.PROJECTION_ORTHOGONAL]:
		camera.projection=projection
		var readings:Array=[]
		for enabled in [false,true,false]:
			root.use_occlusion_culling=enabled
			for frame in 24:
				await process_frame
				await RenderingServer.frame_post_draw
			var picture:=root.get_texture().get_image()
			var red:=0
			var green:=0
			for y in picture.get_height():
				for x in picture.get_width():
					var pixel:=picture.get_pixel(x,y)
					red+=int(pixel.r>.8 and pixel.g<.2 and pixel.b<.2)
					green+=int(pixel.g>.8 and pixel.r<.2 and pixel.b<.2)
			readings.append([red,green])
			if enabled and not output.is_empty():
				picture.save_png(output.path_join("projection-%d.png" % projection))
		assert(readings[0][0]>0 and readings[2][0]>0)
		assert(readings[0][1]>0 and readings[1][1]>0 and readings[2][1]>0)
		if projection==Camera3D.PROJECTION_PERSPECTIVE:
			if expect_bug: assert(readings[1][0]==0,"Stock RC2 regression did not reproduce")
			if expect_fixed: assert(readings[1][0]==readings[0][0],"Visible corner object disappeared")
		else: assert(readings[1][0]==readings[0][0],"Orthographic far depth changed")
		print("Occlusion far-plane projection ",projection," off/on/off red,green pixels ",readings)
	quit()
