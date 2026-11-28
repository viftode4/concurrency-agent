source_filename = "/work/peterson.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.__VERIFIER_attr_t = type { i32 }
%struct.__VERIFIER_file = type { %struct.inode*, i32, i32, %struct.__VERIFIER_mutex_t, i32 }
%struct.__VERIFIER_inode = type { %struct.__VERIFIER_mutex_t, i32, i32, i32, [64 x i8] }
%struct.__VERIFIER_mutex_t = type { i32 }
%struct.inode = type opaque

@flag0 = dso_local global i32 0, align 4, !dbg !0
@flag1 = dso_local global i32 0, align 4, !dbg !18
@turn = dso_local global i32 0, align 4, !dbg !24
@shared_data = dso_local global i32 0, align 4, !dbg !26
@.str = private unnamed_addr constant [17 x i8] c"shared_data == 2\00", align 1
@.str.1 = private unnamed_addr constant [17 x i8] c"/work/peterson.c\00", align 1
@__genmc_dir_inode = dso_local addrspace(42) global %struct.__VERIFIER_inode zeroinitializer, align 4, !dbg !28
@__genmc_dummy_file = dso_local addrspace(42) global %struct.__VERIFIER_file zeroinitializer, align 8, !dbg !46

define dso_local i8* @thread0(i8* noundef %0) #0 !dbg !65 {
1:
	%2 = alloca i8*, align 8
	%3 = alloca i32, align 4
	%4 = alloca i32, align 4
	%5 = alloca i32, align 4
	%6 = alloca i32, align 4
	%7 = alloca i32, align 4
	store i8* %0, i8** %2, align 8
	call void @llvm.dbg.declare(metadata i8** %2, metadata !69, metadata !DIExpression()), !dbg !70
	store i32 1, i32* %3, align 4, !dbg !71
	%8 = load i32, i32* %3, align 4, !dbg !71
	store atomic i32 %8, i32* @flag0 seq_cst, align 4, !dbg !71
	store i32 1, i32* %4, align 4, !dbg !72
	%9 = load i32, i32* %4, align 4, !dbg !72
	store atomic i32 %9, i32* @turn seq_cst, align 4, !dbg !72
	call void @__VERIFIER_loop_begin() #4, !dbg !73
	br label %10, !dbg !73

10:
	call void @__VERIFIER_spin_start() #4, !dbg !75
	%11 = load atomic i32, i32* @flag1 seq_cst, align 4, !dbg !78
	store i32 %11, i32* %5, align 4, !dbg !78
	%12 = load i32, i32* %5, align 4, !dbg !78
	%13 = icmp ne i32 %12, 0, !dbg !78
	br i1 %13, label %14, label %18, !dbg !80

14:
	%15 = load atomic i32, i32* @turn seq_cst, align 4, !dbg !81
	store i32 %15, i32* %6, align 4, !dbg !81
	%16 = load i32, i32* %6, align 4, !dbg !81
	%17 = icmp eq i32 %16, 1, !dbg !82
	br i1 %17, label %19, label %18, !dbg !83

18:
	br label %20, !dbg !84

19:
	call void @__VERIFIER_spin_end(i1 noundef zeroext false) #4, !dbg !85
	br label %10, !dbg !86, !llvm.loop !87

20:
	%21 = load i32, i32* @shared_data, align 4, !dbg !90
	%22 = add nsw i32 %21, 1, !dbg !90
	store i32 %22, i32* @shared_data, align 4, !dbg !90
	store i32 0, i32* %7, align 4, !dbg !91
	%23 = load i32, i32* %7, align 4, !dbg !91
	store atomic i32 %23, i32* @flag0 seq_cst, align 4, !dbg !91
	ret i8* null, !dbg !92
}

declare void @llvm.dbg.declare(metadata %0, metadata %1, metadata %2) #1

declare void @__VERIFIER_loop_begin() #2

declare void @__VERIFIER_spin_start() #2

declare void @__VERIFIER_spin_end(i1 noundef zeroext %0) #2

define dso_local i8* @thread1(i8* noundef %0) #0 !dbg !93 {
1:
	%2 = alloca i8*, align 8
	%3 = alloca i32, align 4
	%4 = alloca i32, align 4
	%5 = alloca i32, align 4
	%6 = alloca i32, align 4
	%7 = alloca i32, align 4
	store i8* %0, i8** %2, align 8
	call void @llvm.dbg.declare(metadata i8** %2, metadata !94, metadata !DIExpression()), !dbg !95
	store i32 1, i32* %3, align 4, !dbg !96
	%8 = load i32, i32* %3, align 4, !dbg !96
	store atomic i32 %8, i32* @flag1 seq_cst, align 4, !dbg !96
	store i32 0, i32* %4, align 4, !dbg !97
	%9 = load i32, i32* %4, align 4, !dbg !97
	store atomic i32 %9, i32* @turn seq_cst, align 4, !dbg !97
	call void @__VERIFIER_loop_begin() #4, !dbg !98
	br label %10, !dbg !98

10:
	call void @__VERIFIER_spin_start() #4, !dbg !100
	%11 = load atomic i32, i32* @flag0 seq_cst, align 4, !dbg !103
	store i32 %11, i32* %5, align 4, !dbg !103
	%12 = load i32, i32* %5, align 4, !dbg !103
	%13 = icmp ne i32 %12, 0, !dbg !103
	br i1 %13, label %14, label %18, !dbg !105

14:
	%15 = load atomic i32, i32* @turn seq_cst, align 4, !dbg !106
	store i32 %15, i32* %6, align 4, !dbg !106
	%16 = load i32, i32* %6, align 4, !dbg !106
	%17 = icmp eq i32 %16, 0, !dbg !107
	br i1 %17, label %19, label %18, !dbg !108

18:
	br label %20, !dbg !109

19:
	call void @__VERIFIER_spin_end(i1 noundef zeroext false) #4, !dbg !110
	br label %10, !dbg !111, !llvm.loop !112

20:
	%21 = load i32, i32* @shared_data, align 4, !dbg !115
	%22 = add nsw i32 %21, 1, !dbg !115
	store i32 %22, i32* @shared_data, align 4, !dbg !115
	store i32 0, i32* %7, align 4, !dbg !116
	%23 = load i32, i32* %7, align 4, !dbg !116
	store atomic i32 %23, i32* @flag1 seq_cst, align 4, !dbg !116
	ret i8* null, !dbg !117
}

define dso_local i32 @main() #0 !dbg !118 {
0:
	%1 = alloca i64, align 8
	%2 = alloca i8**, align 8
	%3 = alloca i8*, align 8
	%4 = alloca i64, align 8
	%5 = alloca i8**, align 8
	%6 = alloca i8*, align 8
	%7 = alloca i64*, align 8
	%8 = alloca %struct.__VERIFIER_attr_t*, align 8
	%9 = alloca i8* (i8*)*, align 8
	%10 = alloca i8*, align 8
	%11 = alloca i64*, align 8
	%12 = alloca %struct.__VERIFIER_attr_t*, align 8
	%13 = alloca i8* (i8*)*, align 8
	%14 = alloca i8*, align 8
	%15 = alloca i32, align 4
	%16 = alloca i64, align 8
	%17 = alloca i64, align 8
	store i32 0, i32* %15, align 4
	call void @llvm.dbg.declare(metadata i64* %16, metadata !121, metadata !DIExpression()), !dbg !126
	call void @llvm.dbg.declare(metadata i64* %17, metadata !127, metadata !DIExpression()), !dbg !128
	call void @llvm.experimental.noalias.scope.decl(metadata !129), !dbg !132
	call void @llvm.experimental.noalias.scope.decl(metadata !133), !dbg !132
	call void @llvm.experimental.noalias.scope.decl(metadata !135), !dbg !132
	store i64* %16, i64** %7, align 8, !noalias !137
	call void @llvm.dbg.declare(metadata i64** %7, metadata !138, metadata !DIExpression()) #4, !dbg !154
	store %struct.__VERIFIER_attr_t* null, %struct.__VERIFIER_attr_t** %8, align 8, !noalias !137
	call void @llvm.dbg.declare(metadata %struct.__VERIFIER_attr_t** %8, metadata !156, metadata !DIExpression()) #4, !dbg !157
	store i8* (i8*)* @thread0, i8* (i8*)** %9, align 8, !noalias !137
	call void @llvm.dbg.declare(metadata i8* (i8*)** %9, metadata !158, metadata !DIExpression()) #4, !dbg !159
	store i8* null, i8** %10, align 8, !noalias !137
	call void @llvm.dbg.declare(metadata i8** %10, metadata !160, metadata !DIExpression()) #4, !dbg !161
	%18 = load %struct.__VERIFIER_attr_t*, %struct.__VERIFIER_attr_t** %8, align 8, !dbg !162, !noalias !137
	%19 = load i8* (i8*)*, i8* (i8*)** %9, align 8, !dbg !163, !noalias !137
	%20 = load i8*, i8** %10, align 8, !dbg !164, !noalias !137
	%21 = call i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef %18, i8* (i8*)* noundef %19, i8* noundef %20) #4, !dbg !165
	%22 = sext i32 %21 to i64, !dbg !165
	%23 = load i64*, i64** %7, align 8, !dbg !166, !noalias !137
	store i64 %22, i64* %23, align 8, !dbg !167
	call void @llvm.experimental.noalias.scope.decl(metadata !168), !dbg !171
	call void @llvm.experimental.noalias.scope.decl(metadata !172), !dbg !171
	call void @llvm.experimental.noalias.scope.decl(metadata !174), !dbg !171
	store i64* %17, i64** %11, align 8, !noalias !176
	call void @llvm.dbg.declare(metadata i64** %11, metadata !138, metadata !DIExpression()) #4, !dbg !177
	store %struct.__VERIFIER_attr_t* null, %struct.__VERIFIER_attr_t** %12, align 8, !noalias !176
	call void @llvm.dbg.declare(metadata %struct.__VERIFIER_attr_t** %12, metadata !156, metadata !DIExpression()) #4, !dbg !179
	store i8* (i8*)* @thread1, i8* (i8*)** %13, align 8, !noalias !176
	call void @llvm.dbg.declare(metadata i8* (i8*)** %13, metadata !158, metadata !DIExpression()) #4, !dbg !180
	store i8* null, i8** %14, align 8, !noalias !176
	call void @llvm.dbg.declare(metadata i8** %14, metadata !160, metadata !DIExpression()) #4, !dbg !181
	%24 = load %struct.__VERIFIER_attr_t*, %struct.__VERIFIER_attr_t** %12, align 8, !dbg !182, !noalias !176
	%25 = load i8* (i8*)*, i8* (i8*)** %13, align 8, !dbg !183, !noalias !176
	%26 = load i8*, i8** %14, align 8, !dbg !184, !noalias !176
	%27 = call i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef %24, i8* (i8*)* noundef %25, i8* noundef %26) #4, !dbg !185
	%28 = sext i32 %27 to i64, !dbg !185
	%29 = load i64*, i64** %11, align 8, !dbg !186, !noalias !176
	store i64 %28, i64* %29, align 8, !dbg !187
	%30 = load i64, i64* %16, align 8, !dbg !188
	store i64 %30, i64* %1, align 8
	call void @llvm.dbg.declare(metadata i64* %1, metadata !189, metadata !DIExpression()) #4, !dbg !194
	store i8** null, i8*** %2, align 8
	call void @llvm.dbg.declare(metadata i8*** %2, metadata !196, metadata !DIExpression()) #4, !dbg !197
	call void @llvm.dbg.declare(metadata i8** %3, metadata !198, metadata !DIExpression()) #4, !dbg !199
	%31 = load i64, i64* %1, align 8, !dbg !200
	%32 = call i8* @__VERIFIER_thread_join(i64 noundef %31) #4, !dbg !201
	store i8* %32, i8** %3, align 8, !dbg !199
	%33 = load i8**, i8*** %2, align 8, !dbg !202
	%34 = icmp ne i8** %33, null, !dbg !204
	br i1 %34, label %35, label %38, !dbg !205

35:
	%36 = load i8*, i8** %3, align 8, !dbg !206
	%37 = load i8**, i8*** %2, align 8, !dbg !207
	store i8* %36, i8** %37, align 8, !dbg !208
	br label %38, !dbg !209

38:
	%39 = load i64, i64* %17, align 8, !dbg !210
	store i64 %39, i64* %4, align 8
	call void @llvm.dbg.declare(metadata i64* %4, metadata !189, metadata !DIExpression()) #4, !dbg !211
	store i8** null, i8*** %5, align 8
	call void @llvm.dbg.declare(metadata i8*** %5, metadata !196, metadata !DIExpression()) #4, !dbg !213
	call void @llvm.dbg.declare(metadata i8** %6, metadata !198, metadata !DIExpression()) #4, !dbg !214
	%40 = load i64, i64* %4, align 8, !dbg !215
	%41 = call i8* @__VERIFIER_thread_join(i64 noundef %40) #4, !dbg !216
	store i8* %41, i8** %6, align 8, !dbg !214
	%42 = load i8**, i8*** %5, align 8, !dbg !217
	%43 = icmp ne i8** %42, null, !dbg !218
	br i1 %43, label %44, label %47, !dbg !219

44:
	%45 = load i8*, i8** %6, align 8, !dbg !220
	%46 = load i8**, i8*** %5, align 8, !dbg !221
	store i8* %45, i8** %46, align 8, !dbg !222
	br label %47, !dbg !223

47:
	%48 = load i32, i32* @shared_data, align 4, !dbg !224
	%49 = icmp eq i32 %48, 2, !dbg !224
	br i1 %49, label %50, label %51, !dbg !224

50:
	br label %52, !dbg !224

51:
	call void @__VERIFIER_assert_fail(i8* noundef getelementptr inbounds ([17 x i8], [17 x i8]* @.str, i64 0, i64 0), i8* noundef getelementptr inbounds ([17 x i8], [17 x i8]* @.str.1, i64 0, i64 0), i32 noundef 63) #4, !dbg !224
	br label %52, !dbg !224

52:
	ret i32 0, !dbg !225
}

declare void @__VERIFIER_assert_fail(i8* noundef %0, i8* noundef %1, i32 noundef %2) #2

declare i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef %0, i8* (i8*)* noundef %1, i8* noundef %2) #2

declare i8* @__VERIFIER_thread_join(i64 noundef %0) #2

declare void @llvm.experimental.noalias.scope.decl(metadata %0) #3

attributes #0 = { noinline nounwind uwtable "frame-pointer"="all" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { nofree nosync nounwind readnone speculatable willreturn }
attributes #2 = { nounwind "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { inaccessiblememonly nofree nosync nounwind willreturn }
attributes #4 = { nounwind }

!llvm.dbg.cu = !{!2}
!llvm.ident = !{!64}
!llvm.module.flags = !{!57, !58, !59, !60, !61, !62, !63}

!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "flag0", scope: !2, file: !20, line: 20, type: !21, isDefinition: true)
!2 = distinct !DICompileUnit(language: DW_LANG_C99, file: !3, producer: "Ubuntu clang version 14.0.0-1ubuntu1.1", emissionKind: FullDebug, enums: !4, retainedTypes: !15, globals: !17, nameTableKind: None)
!3 = !DIFile(filename: "/work/peterson.c", directory: "/", checksumkind: CSK_MD5, checksum: "06a749e7893178d958703cfb370b02c4")
!4 = !{!5}
!5 = !DICompositeType(tag: DW_TAG_enumeration_type, name: "memory_order", file: !6, line: 61, baseType: !7, size: 32, elements: !8)
!6 = !DIFile(filename: "/usr/share/genmc10/include/genmc//include/stdatomic.h", directory: "", checksumkind: CSK_MD5, checksum: "e0b50d9064c5b4d5d741a8c16fbfd08e")
!7 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!8 = !{!9, !10, !11, !12, !13, !14}
!9 = !DIEnumerator(name: "memory_order_relaxed", value: 0)
!10 = !DIEnumerator(name: "memory_order_consume", value: 1)
!11 = !DIEnumerator(name: "memory_order_acquire", value: 2)
!12 = !DIEnumerator(name: "memory_order_release", value: 3)
!13 = !DIEnumerator(name: "memory_order_acq_rel", value: 4)
!14 = !DIEnumerator(name: "memory_order_seq_cst", value: 5)
!15 = !{!16}
!16 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!17 = !{!0, !18, !24, !26, !28, !46}
!18 = !DIGlobalVariableExpression(var: !19, expr: !DIExpression())
!19 = distinct !DIGlobalVariable(name: "flag1", scope: !2, file: !20, line: 21, type: !21, isDefinition: true)
!20 = !DIFile(filename: "/work/peterson.c", directory: "", checksumkind: CSK_MD5, checksum: "06a749e7893178d958703cfb370b02c4")
!21 = !DIDerivedType(tag: DW_TAG_typedef, name: "atomic_int", file: !6, line: 97, baseType: !22)
!22 = !DIDerivedType(tag: DW_TAG_atomic_type, baseType: !23)
!23 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!24 = !DIGlobalVariableExpression(var: !25, expr: !DIExpression())
!25 = distinct !DIGlobalVariable(name: "turn", scope: !2, file: !20, line: 22, type: !21, isDefinition: true)
!26 = !DIGlobalVariableExpression(var: !27, expr: !DIExpression())
!27 = distinct !DIGlobalVariable(name: "shared_data", scope: !2, file: !20, line: 23, type: !23, isDefinition: true)
!28 = !DIGlobalVariableExpression(var: !29, expr: !DIExpression())
!29 = distinct !DIGlobalVariable(name: "__genmc_dir_inode", scope: !2, file: !30, line: 66, type: !31, isDefinition: true)
!30 = !DIFile(filename: "/usr/share/genmc10/include/genmc//include/genmc_internal.h", directory: "", checksumkind: CSK_MD5, checksum: "8bc0f95ad81f9481c3c796697d58ae3b")
!31 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "__VERIFIER_inode", file: !30, line: 43, size: 640, elements: !32)
!32 = !{!33, !38, !39, !40, !41}
!33 = !DIDerivedType(tag: DW_TAG_member, name: "lock", scope: !31, file: !30, line: 45, baseType: !34, size: 32)
!34 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_mutex_t", file: !30, line: 27, baseType: !35)
!35 = distinct !DICompositeType(tag: DW_TAG_structure_type, file: !30, line: 27, size: 32, elements: !36)
!36 = !{!37}
!37 = !DIDerivedType(tag: DW_TAG_member, name: "__private", scope: !35, file: !30, line: 27, baseType: !23, size: 32)
!38 = !DIDerivedType(tag: DW_TAG_member, name: "i_size", scope: !31, file: !30, line: 46, baseType: !23, size: 32, offset: 32)
!39 = !DIDerivedType(tag: DW_TAG_member, name: "i_transaction", scope: !31, file: !30, line: 49, baseType: !23, size: 32, offset: 64)
!40 = !DIDerivedType(tag: DW_TAG_member, name: "i_disksize", scope: !31, file: !30, line: 54, baseType: !23, size: 32, offset: 96)
!41 = !DIDerivedType(tag: DW_TAG_member, name: "data", scope: !31, file: !30, line: 55, baseType: !42, size: 512, offset: 128)
!42 = !DICompositeType(tag: DW_TAG_array_type, baseType: !43, size: 512, elements: !44)
!43 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!44 = !{!45}
!45 = !DISubrange(count: 64)
!46 = !DIGlobalVariableExpression(var: !47, expr: !DIExpression())
!47 = distinct !DIGlobalVariable(name: "__genmc_dummy_file", scope: !2, file: !30, line: 67, type: !48, isDefinition: true)
!48 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "__VERIFIER_file", file: !30, line: 58, size: 192, elements: !49)
!49 = !{!50, !53, !54, !55, !56}
!50 = !DIDerivedType(tag: DW_TAG_member, name: "inode", scope: !48, file: !30, line: 59, baseType: !51, size: 64)
!51 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !52, size: 64)
!52 = !DICompositeType(tag: DW_TAG_structure_type, name: "inode", file: !30, line: 59, flags: DIFlagFwdDecl)
!53 = !DIDerivedType(tag: DW_TAG_member, name: "count", scope: !48, file: !30, line: 60, baseType: !7, size: 32, offset: 64)
!54 = !DIDerivedType(tag: DW_TAG_member, name: "flags", scope: !48, file: !30, line: 61, baseType: !7, size: 32, offset: 96)
!55 = !DIDerivedType(tag: DW_TAG_member, name: "pos_lock", scope: !48, file: !30, line: 62, baseType: !34, size: 32, offset: 128)
!56 = !DIDerivedType(tag: DW_TAG_member, name: "pos", scope: !48, file: !30, line: 63, baseType: !23, size: 32, offset: 160)
!57 = !{i32 7, !"Dwarf Version", i32 5}
!58 = !{i32 2, !"Debug Info Version", i32 3}
!59 = !{i32 1, !"wchar_size", i32 4}
!60 = !{i32 7, !"PIC Level", i32 2}
!61 = !{i32 7, !"PIE Level", i32 2}
!62 = !{i32 7, !"uwtable", i32 1}
!63 = !{i32 7, !"frame-pointer", i32 2}
!64 = !{!"Ubuntu clang version 14.0.0-1ubuntu1.1"}
!65 = distinct !DISubprogram(name: "thread0", scope: !20, file: !20, line: 25, type: !66, scopeLine: 25, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !68)
!66 = !DISubroutineType(types: !67)
!67 = !{!16, !16}
!68 = !{}
!69 = !DILocalVariable(name: "arg", arg: 1, scope: !65, file: !20, line: 25, type: !16)
!70 = !DILocation(line: 25, column: 21, scope: !65)
!71 = !DILocation(line: 26, column: 5, scope: !65)
!72 = !DILocation(line: 27, column: 5, scope: !65)
!73 = !DILocation(line: 28, column: 10, scope: !74)
!74 = distinct !DILexicalBlock(scope: !65, file: !20, line: 28, column: 5)
!75 = !DILocation(line: 29, column: 9, scope: !76)
!76 = distinct !DILexicalBlock(scope: !77, file: !20, line: 28, column: 37)
!77 = distinct !DILexicalBlock(scope: !74, file: !20, line: 28, column: 5)
!78 = !DILocation(line: 30, column: 15, scope: !79)
!79 = distinct !DILexicalBlock(scope: !76, file: !20, line: 30, column: 13)
!80 = !DILocation(line: 30, column: 66, scope: !79)
!81 = !DILocation(line: 31, column: 15, scope: !79)
!82 = !DILocation(line: 31, column: 65, scope: !79)
!83 = !DILocation(line: 30, column: 13, scope: !76)
!84 = !DILocation(line: 32, column: 13, scope: !79)
!85 = !DILocation(line: 33, column: 9, scope: !76)
!86 = !DILocation(line: 28, column: 5, scope: !77)
!87 = distinct !{!87, !88, !89}
!88 = !DILocation(line: 28, column: 5, scope: !74)
!89 = !DILocation(line: 34, column: 5, scope: !74)
!90 = !DILocation(line: 36, column: 16, scope: !65)
!91 = !DILocation(line: 37, column: 5, scope: !65)
!92 = !DILocation(line: 38, column: 5, scope: !65)
!93 = distinct !DISubprogram(name: "thread1", scope: !20, file: !20, line: 41, type: !66, scopeLine: 41, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !68)
!94 = !DILocalVariable(name: "arg", arg: 1, scope: !93, file: !20, line: 41, type: !16)
!95 = !DILocation(line: 41, column: 21, scope: !93)
!96 = !DILocation(line: 42, column: 5, scope: !93)
!97 = !DILocation(line: 43, column: 5, scope: !93)
!98 = !DILocation(line: 44, column: 10, scope: !99)
!99 = distinct !DILexicalBlock(scope: !93, file: !20, line: 44, column: 5)
!100 = !DILocation(line: 45, column: 9, scope: !101)
!101 = distinct !DILexicalBlock(scope: !102, file: !20, line: 44, column: 37)
!102 = distinct !DILexicalBlock(scope: !99, file: !20, line: 44, column: 5)
!103 = !DILocation(line: 46, column: 15, scope: !104)
!104 = distinct !DILexicalBlock(scope: !101, file: !20, line: 46, column: 13)
!105 = !DILocation(line: 46, column: 66, scope: !104)
!106 = !DILocation(line: 47, column: 15, scope: !104)
!107 = !DILocation(line: 47, column: 65, scope: !104)
!108 = !DILocation(line: 46, column: 13, scope: !101)
!109 = !DILocation(line: 48, column: 13, scope: !104)
!110 = !DILocation(line: 49, column: 9, scope: !101)
!111 = !DILocation(line: 44, column: 5, scope: !102)
!112 = distinct !{!112, !113, !114}
!113 = !DILocation(line: 44, column: 5, scope: !99)
!114 = !DILocation(line: 50, column: 5, scope: !99)
!115 = !DILocation(line: 52, column: 16, scope: !93)
!116 = !DILocation(line: 53, column: 5, scope: !93)
!117 = !DILocation(line: 54, column: 5, scope: !93)
!118 = distinct !DISubprogram(name: "main", scope: !20, file: !20, line: 57, type: !119, scopeLine: 57, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !68)
!119 = !DISubroutineType(types: !120)
!120 = !{!23}
!121 = !DILocalVariable(name: "t0", scope: !118, file: !20, line: 58, type: !122)
!122 = !DIDerivedType(tag: DW_TAG_typedef, name: "pthread_t", file: !123, line: 44, baseType: !124)
!123 = !DIFile(filename: "/usr/share/genmc10/include/genmc//include/pthread.h", directory: "", checksumkind: CSK_MD5, checksum: "4250a3148c13dc50b0bcc5f9c2df825e")
!124 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_thread_t", file: !30, line: 18, baseType: !125)
!125 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!126 = !DILocation(line: 58, column: 15, scope: !118)
!127 = !DILocalVariable(name: "t1", scope: !118, file: !20, line: 58, type: !122)
!128 = !DILocation(line: 58, column: 19, scope: !118)
!129 = !{!130}
!130 = distinct !{!130, !131, !"pthread_create: argument 0"}
!131 = distinct !{!131, !"pthread_create"}
!132 = !DILocation(line: 59, column: 5, scope: !118)
!133 = !{!134}
!134 = distinct !{!134, !131, !"pthread_create: argument 1"}
!135 = !{!136}
!136 = distinct !{!136, !131, !"pthread_create: argument 2"}
!137 = !{!130, !134, !136}
!138 = !DILocalVariable(name: "__newthread", arg: 1, scope: !139, file: !123, line: 138, type: !142)
!139 = distinct !DISubprogram(name: "pthread_create", scope: !123, file: !123, line: 138, type: !140, scopeLine: 142, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !2, retainedNodes: !68)
!140 = !DISubroutineType(types: !141)
!141 = !{!23, !142, !144, !152, !153}
!142 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !143)
!143 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !122, size: 64)
!144 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !145)
!145 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !146, size: 64)
!146 = !DIDerivedType(tag: DW_TAG_const_type, baseType: !147)
!147 = !DIDerivedType(tag: DW_TAG_typedef, name: "pthread_attr_t", file: !123, line: 32, baseType: !148)
!148 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_attr_t", file: !30, line: 19, baseType: !149)
!149 = distinct !DICompositeType(tag: DW_TAG_structure_type, file: !30, line: 19, size: 32, elements: !150)
!150 = !{!151}
!151 = !DIDerivedType(tag: DW_TAG_member, name: "__private", scope: !149, file: !30, line: 19, baseType: !23, size: 32)
!152 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !66, size: 64)
!153 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !16)
!154 = !DILocation(line: 138, column: 42, scope: !139, inlinedAt: !155)
!155 = distinct !DILocation(line: 59, column: 5, scope: !118)
!156 = !DILocalVariable(name: "__attr", arg: 2, scope: !139, file: !123, line: 139, type: !144)
!157 = !DILocation(line: 139, column: 39, scope: !139, inlinedAt: !155)
!158 = !DILocalVariable(name: "__start_routine", arg: 3, scope: !139, file: !123, line: 140, type: !152)
!159 = !DILocation(line: 140, column: 14, scope: !139, inlinedAt: !155)
!160 = !DILocalVariable(name: "__arg", arg: 4, scope: !139, file: !123, line: 141, type: !153)
!161 = !DILocation(line: 141, column: 23, scope: !139, inlinedAt: !155)
!162 = !DILocation(line: 143, column: 44, scope: !139, inlinedAt: !155)
!163 = !DILocation(line: 143, column: 52, scope: !139, inlinedAt: !155)
!164 = !DILocation(line: 143, column: 69, scope: !139, inlinedAt: !155)
!165 = !DILocation(line: 143, column: 19, scope: !139, inlinedAt: !155)
!166 = !DILocation(line: 143, column: 4, scope: !139, inlinedAt: !155)
!167 = !DILocation(line: 143, column: 17, scope: !139, inlinedAt: !155)
!168 = !{!169}
!169 = distinct !{!169, !170, !"pthread_create: argument 0"}
!170 = distinct !{!170, !"pthread_create"}
!171 = !DILocation(line: 60, column: 5, scope: !118)
!172 = !{!173}
!173 = distinct !{!173, !170, !"pthread_create: argument 1"}
!174 = !{!175}
!175 = distinct !{!175, !170, !"pthread_create: argument 2"}
!176 = !{!169, !173, !175}
!177 = !DILocation(line: 138, column: 42, scope: !139, inlinedAt: !178)
!178 = distinct !DILocation(line: 60, column: 5, scope: !118)
!179 = !DILocation(line: 139, column: 39, scope: !139, inlinedAt: !178)
!180 = !DILocation(line: 140, column: 14, scope: !139, inlinedAt: !178)
!181 = !DILocation(line: 141, column: 23, scope: !139, inlinedAt: !178)
!182 = !DILocation(line: 143, column: 44, scope: !139, inlinedAt: !178)
!183 = !DILocation(line: 143, column: 52, scope: !139, inlinedAt: !178)
!184 = !DILocation(line: 143, column: 69, scope: !139, inlinedAt: !178)
!185 = !DILocation(line: 143, column: 19, scope: !139, inlinedAt: !178)
!186 = !DILocation(line: 143, column: 4, scope: !139, inlinedAt: !178)
!187 = !DILocation(line: 143, column: 17, scope: !139, inlinedAt: !178)
!188 = !DILocation(line: 61, column: 18, scope: !118)
!189 = !DILocalVariable(name: "__th", arg: 1, scope: !190, file: !123, line: 158, type: !122)
!190 = distinct !DISubprogram(name: "pthread_join", scope: !123, file: !123, line: 158, type: !191, scopeLine: 159, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !2, retainedNodes: !68)
!191 = !DISubroutineType(types: !192)
!192 = !{!23, !122, !193}
!193 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !16, size: 64)
!194 = !DILocation(line: 158, column: 28, scope: !190, inlinedAt: !195)
!195 = distinct !DILocation(line: 61, column: 5, scope: !118)
!196 = !DILocalVariable(name: "__thread_return", arg: 2, scope: !190, file: !123, line: 158, type: !193)
!197 = !DILocation(line: 158, column: 41, scope: !190, inlinedAt: !195)
!198 = !DILocalVariable(name: "__retval", scope: !190, file: !123, line: 160, type: !16)
!199 = !DILocation(line: 160, column: 8, scope: !190, inlinedAt: !195)
!200 = !DILocation(line: 160, column: 42, scope: !190, inlinedAt: !195)
!201 = !DILocation(line: 160, column: 19, scope: !190, inlinedAt: !195)
!202 = !DILocation(line: 161, column: 6, scope: !203, inlinedAt: !195)
!203 = distinct !DILexicalBlock(scope: !190, file: !123, line: 161, column: 6)
!204 = !DILocation(line: 161, column: 22, scope: !203, inlinedAt: !195)
!205 = !DILocation(line: 161, column: 6, scope: !190, inlinedAt: !195)
!206 = !DILocation(line: 162, column: 24, scope: !203, inlinedAt: !195)
!207 = !DILocation(line: 162, column: 5, scope: !203, inlinedAt: !195)
!208 = !DILocation(line: 162, column: 22, scope: !203, inlinedAt: !195)
!209 = !DILocation(line: 162, column: 3, scope: !203, inlinedAt: !195)
!210 = !DILocation(line: 62, column: 18, scope: !118)
!211 = !DILocation(line: 158, column: 28, scope: !190, inlinedAt: !212)
!212 = distinct !DILocation(line: 62, column: 5, scope: !118)
!213 = !DILocation(line: 158, column: 41, scope: !190, inlinedAt: !212)
!214 = !DILocation(line: 160, column: 8, scope: !190, inlinedAt: !212)
!215 = !DILocation(line: 160, column: 42, scope: !190, inlinedAt: !212)
!216 = !DILocation(line: 160, column: 19, scope: !190, inlinedAt: !212)
!217 = !DILocation(line: 161, column: 6, scope: !203, inlinedAt: !212)
!218 = !DILocation(line: 161, column: 22, scope: !203, inlinedAt: !212)
!219 = !DILocation(line: 161, column: 6, scope: !190, inlinedAt: !212)
!220 = !DILocation(line: 162, column: 24, scope: !203, inlinedAt: !212)
!221 = !DILocation(line: 162, column: 5, scope: !203, inlinedAt: !212)
!222 = !DILocation(line: 162, column: 22, scope: !203, inlinedAt: !212)
!223 = !DILocation(line: 162, column: 3, scope: !203, inlinedAt: !212)
!224 = !DILocation(line: 63, column: 5, scope: !118)
!225 = !DILocation(line: 64, column: 5, scope: !118)
