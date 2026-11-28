; ModuleID = '/work/counter.c'
source_filename = "/work/counter.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.__VERIFIER_inode = type { %struct.__VERIFIER_mutex_t, i32, i32, i32, [64 x i8] }
%struct.__VERIFIER_mutex_t = type { i32 }
%struct.__VERIFIER_file = type { %struct.inode*, i32, i32, %struct.__VERIFIER_mutex_t, i32 }
%struct.inode = type opaque
%struct.__VERIFIER_attr_t = type { i32 }

@counter = dso_local global i32 0, align 4, !dbg !0
@done_count = dso_local global i32 0, align 4, !dbg !7
@.str = private unnamed_addr constant [31 x i8] c"val == NUM_THREADS * NUM_ITERS\00", align 1
@.str.1 = private unnamed_addr constant [16 x i8] c"/work/counter.c\00", align 1
@__genmc_dir_inode = dso_local addrspace(42) global %struct.__VERIFIER_inode zeroinitializer, align 4, !dbg !11
@__genmc_dummy_file = dso_local addrspace(42) global %struct.__VERIFIER_file zeroinitializer, align 8, !dbg !29

; Function Attrs: noinline nounwind uwtable
define dso_local i8* @incrementer(i8* noundef %0) #0 !dbg !49 {
  %2 = alloca i8*, align 8
  %3 = alloca i32, align 4
  %4 = alloca i32, align 4
  %5 = alloca i32, align 4
  %6 = alloca i32, align 4
  %7 = alloca i32, align 4
  store i8* %0, i8** %2, align 8
  call void @llvm.dbg.declare(metadata i8** %2, metadata !53, metadata !DIExpression()), !dbg !54
  call void @llvm.dbg.declare(metadata i32* %3, metadata !55, metadata !DIExpression()), !dbg !57
  store i32 0, i32* %3, align 4, !dbg !57
  br label %8, !dbg !58

8:                                                ; preds = %15, %1
  %9 = load i32, i32* %3, align 4, !dbg !59
  %10 = icmp slt i32 %9, 10, !dbg !61
  br i1 %10, label %11, label %18, !dbg !62

11:                                               ; preds = %8
  store i32 1, i32* %4, align 4, !dbg !63
  %12 = load i32, i32* %4, align 4, !dbg !63
  %13 = atomicrmw add i32* @counter, i32 %12 seq_cst, align 4, !dbg !63
  store i32 %13, i32* %5, align 4, !dbg !63
  %14 = load i32, i32* %5, align 4, !dbg !63
  br label %15, !dbg !65

15:                                               ; preds = %11
  %16 = load i32, i32* %3, align 4, !dbg !66
  %17 = add nsw i32 %16, 1, !dbg !66
  store i32 %17, i32* %3, align 4, !dbg !66
  br label %8, !dbg !67, !llvm.loop !68

18:                                               ; preds = %8
  store i32 1, i32* %6, align 4, !dbg !71
  %19 = load i32, i32* %6, align 4, !dbg !71
  %20 = atomicrmw add i32* @done_count, i32 %19 seq_cst, align 4, !dbg !71
  store i32 %20, i32* %7, align 4, !dbg !71
  %21 = load i32, i32* %7, align 4, !dbg !71
  ret i8* null, !dbg !72
}

; Function Attrs: nofree nosync nounwind readnone speculatable willreturn
declare void @llvm.dbg.declare(metadata, metadata, metadata) #1

; Function Attrs: noinline nounwind uwtable
define dso_local i8* @reader(i8* noundef %0) #0 !dbg !73 {
  %2 = alloca i8*, align 8
  %3 = alloca i32, align 4
  %4 = alloca i32, align 4
  %5 = alloca i32, align 4
  store i8* %0, i8** %2, align 8
  call void @llvm.dbg.declare(metadata i8** %2, metadata !74, metadata !DIExpression()), !dbg !75
  br label %6, !dbg !76

6:                                                ; preds = %10, %1
  %7 = load atomic i32, i32* @done_count seq_cst, align 4, !dbg !77
  store i32 %7, i32* %3, align 4, !dbg !77
  %8 = load i32, i32* %3, align 4, !dbg !77
  %9 = icmp slt i32 %8, 2, !dbg !78
  br i1 %9, label %10, label %11, !dbg !76

10:                                               ; preds = %6
  br label %6, !dbg !76, !llvm.loop !79

11:                                               ; preds = %6
  call void @llvm.dbg.declare(metadata i32* %4, metadata !81, metadata !DIExpression()), !dbg !82
  %12 = load atomic i32, i32* @counter seq_cst, align 4, !dbg !83
  store i32 %12, i32* %5, align 4, !dbg !83
  %13 = load i32, i32* %5, align 4, !dbg !83
  store i32 %13, i32* %4, align 4, !dbg !82
  %14 = load i32, i32* %4, align 4, !dbg !84
  %15 = icmp eq i32 %14, 20, !dbg !84
  br i1 %15, label %16, label %17, !dbg !84

16:                                               ; preds = %11
  br label %18, !dbg !84

17:                                               ; preds = %11
  call void @__VERIFIER_assert_fail(i8* noundef getelementptr inbounds ([31 x i8], [31 x i8]* @.str, i64 0, i64 0), i8* noundef getelementptr inbounds ([16 x i8], [16 x i8]* @.str.1, i64 0, i64 0), i32 noundef 35) #4, !dbg !84
  br label %18, !dbg !84

18:                                               ; preds = %17, %16
  ret i8* null, !dbg !85
}

; Function Attrs: nounwind
declare void @__VERIFIER_assert_fail(i8* noundef, i8* noundef, i32 noundef) #2

; Function Attrs: noinline nounwind uwtable
define dso_local i32 @main() #0 !dbg !86 {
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
  %16 = alloca [2 x i64], align 16
  %17 = alloca i64, align 8
  %18 = alloca i32, align 4
  %19 = alloca i32, align 4
  store i32 0, i32* %15, align 4
  call void @llvm.dbg.declare(metadata [2 x i64]* %16, metadata !89, metadata !DIExpression()), !dbg !97
  call void @llvm.dbg.declare(metadata i64* %17, metadata !98, metadata !DIExpression()), !dbg !99
  call void @llvm.dbg.declare(metadata i32* %18, metadata !100, metadata !DIExpression()), !dbg !102
  store i32 0, i32* %18, align 4, !dbg !102
  br label %20, !dbg !103

20:                                               ; preds = %33, %0
  %21 = load i32, i32* %18, align 4, !dbg !104
  %22 = icmp slt i32 %21, 2, !dbg !106
  br i1 %22, label %23, label %36, !dbg !107

23:                                               ; preds = %20
  %24 = load i32, i32* %18, align 4, !dbg !108
  %25 = sext i32 %24 to i64, !dbg !109
  %26 = getelementptr inbounds [2 x i64], [2 x i64]* %16, i64 0, i64 %25, !dbg !109
  call void @llvm.experimental.noalias.scope.decl(metadata !110), !dbg !113
  call void @llvm.experimental.noalias.scope.decl(metadata !114), !dbg !113
  call void @llvm.experimental.noalias.scope.decl(metadata !116), !dbg !113
  store i64* %26, i64** %7, align 8, !noalias !118
  call void @llvm.dbg.declare(metadata i64** %7, metadata !119, metadata !DIExpression()) #4, !dbg !135
  store %struct.__VERIFIER_attr_t* null, %struct.__VERIFIER_attr_t** %8, align 8, !noalias !118
  call void @llvm.dbg.declare(metadata %struct.__VERIFIER_attr_t** %8, metadata !137, metadata !DIExpression()) #4, !dbg !138
  store i8* (i8*)* @incrementer, i8* (i8*)** %9, align 8, !noalias !118
  call void @llvm.dbg.declare(metadata i8* (i8*)** %9, metadata !139, metadata !DIExpression()) #4, !dbg !140
  store i8* null, i8** %10, align 8, !noalias !118
  call void @llvm.dbg.declare(metadata i8** %10, metadata !141, metadata !DIExpression()) #4, !dbg !142
  %27 = load %struct.__VERIFIER_attr_t*, %struct.__VERIFIER_attr_t** %8, align 8, !dbg !143, !noalias !118
  %28 = load i8* (i8*)*, i8* (i8*)** %9, align 8, !dbg !144, !noalias !118
  %29 = load i8*, i8** %10, align 8, !dbg !145, !noalias !118
  %30 = call i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef %27, i8* (i8*)* noundef %28, i8* noundef %29) #4, !dbg !146
  %31 = sext i32 %30 to i64, !dbg !146
  %32 = load i64*, i64** %7, align 8, !dbg !147, !noalias !118
  store i64 %31, i64* %32, align 8, !dbg !148
  br label %33, !dbg !113

33:                                               ; preds = %23
  %34 = load i32, i32* %18, align 4, !dbg !149
  %35 = add nsw i32 %34, 1, !dbg !149
  store i32 %35, i32* %18, align 4, !dbg !149
  br label %20, !dbg !150, !llvm.loop !151

36:                                               ; preds = %20
  call void @llvm.experimental.noalias.scope.decl(metadata !153), !dbg !156
  call void @llvm.experimental.noalias.scope.decl(metadata !157), !dbg !156
  call void @llvm.experimental.noalias.scope.decl(metadata !159), !dbg !156
  store i64* %17, i64** %11, align 8, !noalias !161
  call void @llvm.dbg.declare(metadata i64** %11, metadata !119, metadata !DIExpression()) #4, !dbg !162
  store %struct.__VERIFIER_attr_t* null, %struct.__VERIFIER_attr_t** %12, align 8, !noalias !161
  call void @llvm.dbg.declare(metadata %struct.__VERIFIER_attr_t** %12, metadata !137, metadata !DIExpression()) #4, !dbg !164
  store i8* (i8*)* @reader, i8* (i8*)** %13, align 8, !noalias !161
  call void @llvm.dbg.declare(metadata i8* (i8*)** %13, metadata !139, metadata !DIExpression()) #4, !dbg !165
  store i8* null, i8** %14, align 8, !noalias !161
  call void @llvm.dbg.declare(metadata i8** %14, metadata !141, metadata !DIExpression()) #4, !dbg !166
  %37 = load %struct.__VERIFIER_attr_t*, %struct.__VERIFIER_attr_t** %12, align 8, !dbg !167, !noalias !161
  %38 = load i8* (i8*)*, i8* (i8*)** %13, align 8, !dbg !168, !noalias !161
  %39 = load i8*, i8** %14, align 8, !dbg !169, !noalias !161
  %40 = call i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef %37, i8* (i8*)* noundef %38, i8* noundef %39) #4, !dbg !170
  %41 = sext i32 %40 to i64, !dbg !170
  %42 = load i64*, i64** %11, align 8, !dbg !171, !noalias !161
  store i64 %41, i64* %42, align 8, !dbg !172
  call void @llvm.dbg.declare(metadata i32* %19, metadata !173, metadata !DIExpression()), !dbg !175
  store i32 0, i32* %19, align 4, !dbg !175
  br label %43, !dbg !176

43:                                               ; preds = %59, %36
  %44 = load i32, i32* %19, align 4, !dbg !177
  %45 = icmp slt i32 %44, 2, !dbg !179
  br i1 %45, label %46, label %62, !dbg !180

46:                                               ; preds = %43
  %47 = load i32, i32* %19, align 4, !dbg !181
  %48 = sext i32 %47 to i64, !dbg !182
  %49 = getelementptr inbounds [2 x i64], [2 x i64]* %16, i64 0, i64 %48, !dbg !182
  %50 = load i64, i64* %49, align 8, !dbg !182
  store i64 %50, i64* %1, align 8
  call void @llvm.dbg.declare(metadata i64* %1, metadata !183, metadata !DIExpression()) #4, !dbg !188
  store i8** null, i8*** %2, align 8
  call void @llvm.dbg.declare(metadata i8*** %2, metadata !190, metadata !DIExpression()) #4, !dbg !191
  call void @llvm.dbg.declare(metadata i8** %3, metadata !192, metadata !DIExpression()) #4, !dbg !193
  %51 = load i64, i64* %1, align 8, !dbg !194
  %52 = call i8* @__VERIFIER_thread_join(i64 noundef %51) #4, !dbg !195
  store i8* %52, i8** %3, align 8, !dbg !193
  %53 = load i8**, i8*** %2, align 8, !dbg !196
  %54 = icmp ne i8** %53, null, !dbg !198
  br i1 %54, label %55, label %58, !dbg !199

55:                                               ; preds = %46
  %56 = load i8*, i8** %3, align 8, !dbg !200
  %57 = load i8**, i8*** %2, align 8, !dbg !201
  store i8* %56, i8** %57, align 8, !dbg !202
  br label %58, !dbg !203

58:                                               ; preds = %46, %55
  br label %59, !dbg !204

59:                                               ; preds = %58
  %60 = load i32, i32* %19, align 4, !dbg !205
  %61 = add nsw i32 %60, 1, !dbg !205
  store i32 %61, i32* %19, align 4, !dbg !205
  br label %43, !dbg !206, !llvm.loop !207

62:                                               ; preds = %43
  %63 = load i64, i64* %17, align 8, !dbg !209
  store i64 %63, i64* %4, align 8
  call void @llvm.dbg.declare(metadata i64* %4, metadata !183, metadata !DIExpression()) #4, !dbg !210
  store i8** null, i8*** %5, align 8
  call void @llvm.dbg.declare(metadata i8*** %5, metadata !190, metadata !DIExpression()) #4, !dbg !212
  call void @llvm.dbg.declare(metadata i8** %6, metadata !192, metadata !DIExpression()) #4, !dbg !213
  %64 = load i64, i64* %4, align 8, !dbg !214
  %65 = call i8* @__VERIFIER_thread_join(i64 noundef %64) #4, !dbg !215
  store i8* %65, i8** %6, align 8, !dbg !213
  %66 = load i8**, i8*** %5, align 8, !dbg !216
  %67 = icmp ne i8** %66, null, !dbg !217
  br i1 %67, label %68, label %71, !dbg !218

68:                                               ; preds = %62
  %69 = load i8*, i8** %6, align 8, !dbg !219
  %70 = load i8**, i8*** %5, align 8, !dbg !220
  store i8* %69, i8** %70, align 8, !dbg !221
  br label %71, !dbg !222

71:                                               ; preds = %62, %68
  ret i32 0, !dbg !223
}

; Function Attrs: nounwind
declare i32 @__VERIFIER_thread_create(%struct.__VERIFIER_attr_t* noundef, i8* (i8*)* noundef, i8* noundef) #2

; Function Attrs: nounwind
declare i8* @__VERIFIER_thread_join(i64 noundef) #2

; Function Attrs: inaccessiblememonly nofree nosync nounwind willreturn
declare void @llvm.experimental.noalias.scope.decl(metadata) #3

attributes #0 = { noinline nounwind uwtable "frame-pointer"="all" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { nofree nosync nounwind readnone speculatable willreturn }
attributes #2 = { nounwind "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { inaccessiblememonly nofree nosync nounwind willreturn }
attributes #4 = { nounwind }

!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!41, !42, !43, !44, !45, !46, !47}
!llvm.ident = !{!48}

!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "counter", scope: !2, file: !9, line: 17, type: !10, isLocal: false, isDefinition: true)
!2 = distinct !DICompileUnit(language: DW_LANG_C99, file: !3, producer: "Ubuntu clang version 14.0.0-1ubuntu1.1", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
!3 = !DIFile(filename: "/work/counter.c", directory: "/", checksumkind: CSK_MD5, checksum: "de6c8dad692e78a51efbf49521744ec5")
!4 = !{!5}
!5 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!6 = !{!0, !7, !11, !29}
!7 = !DIGlobalVariableExpression(var: !8, expr: !DIExpression())
!8 = distinct !DIGlobalVariable(name: "done_count", scope: !2, file: !9, line: 18, type: !10, isLocal: false, isDefinition: true)
!9 = !DIFile(filename: "/work/counter.c", directory: "", checksumkind: CSK_MD5, checksum: "de6c8dad692e78a51efbf49521744ec5")
!10 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!11 = !DIGlobalVariableExpression(var: !12, expr: !DIExpression())
!12 = distinct !DIGlobalVariable(name: "__genmc_dir_inode", scope: !2, file: !13, line: 66, type: !14, isLocal: false, isDefinition: true)
!13 = !DIFile(filename: "/usr/share/genmc10/include/genmc//include/genmc_internal.h", directory: "", checksumkind: CSK_MD5, checksum: "8bc0f95ad81f9481c3c796697d58ae3b")
!14 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "__VERIFIER_inode", file: !13, line: 43, size: 640, elements: !15)
!15 = !{!16, !21, !22, !23, !24}
!16 = !DIDerivedType(tag: DW_TAG_member, name: "lock", scope: !14, file: !13, line: 45, baseType: !17, size: 32)
!17 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_mutex_t", file: !13, line: 27, baseType: !18)
!18 = distinct !DICompositeType(tag: DW_TAG_structure_type, file: !13, line: 27, size: 32, elements: !19)
!19 = !{!20}
!20 = !DIDerivedType(tag: DW_TAG_member, name: "__private", scope: !18, file: !13, line: 27, baseType: !10, size: 32)
!21 = !DIDerivedType(tag: DW_TAG_member, name: "i_size", scope: !14, file: !13, line: 46, baseType: !10, size: 32, offset: 32)
!22 = !DIDerivedType(tag: DW_TAG_member, name: "i_transaction", scope: !14, file: !13, line: 49, baseType: !10, size: 32, offset: 64)
!23 = !DIDerivedType(tag: DW_TAG_member, name: "i_disksize", scope: !14, file: !13, line: 54, baseType: !10, size: 32, offset: 96)
!24 = !DIDerivedType(tag: DW_TAG_member, name: "data", scope: !14, file: !13, line: 55, baseType: !25, size: 512, offset: 128)
!25 = !DICompositeType(tag: DW_TAG_array_type, baseType: !26, size: 512, elements: !27)
!26 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!27 = !{!28}
!28 = !DISubrange(count: 64)
!29 = !DIGlobalVariableExpression(var: !30, expr: !DIExpression())
!30 = distinct !DIGlobalVariable(name: "__genmc_dummy_file", scope: !2, file: !13, line: 67, type: !31, isLocal: false, isDefinition: true)
!31 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "__VERIFIER_file", file: !13, line: 58, size: 192, elements: !32)
!32 = !{!33, !36, !38, !39, !40}
!33 = !DIDerivedType(tag: DW_TAG_member, name: "inode", scope: !31, file: !13, line: 59, baseType: !34, size: 64)
!34 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !35, size: 64)
!35 = !DICompositeType(tag: DW_TAG_structure_type, name: "inode", file: !13, line: 59, flags: DIFlagFwdDecl)
!36 = !DIDerivedType(tag: DW_TAG_member, name: "count", scope: !31, file: !13, line: 60, baseType: !37, size: 32, offset: 64)
!37 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!38 = !DIDerivedType(tag: DW_TAG_member, name: "flags", scope: !31, file: !13, line: 61, baseType: !37, size: 32, offset: 96)
!39 = !DIDerivedType(tag: DW_TAG_member, name: "pos_lock", scope: !31, file: !13, line: 62, baseType: !17, size: 32, offset: 128)
!40 = !DIDerivedType(tag: DW_TAG_member, name: "pos", scope: !31, file: !13, line: 63, baseType: !10, size: 32, offset: 160)
!41 = !{i32 7, !"Dwarf Version", i32 5}
!42 = !{i32 2, !"Debug Info Version", i32 3}
!43 = !{i32 1, !"wchar_size", i32 4}
!44 = !{i32 7, !"PIC Level", i32 2}
!45 = !{i32 7, !"PIE Level", i32 2}
!46 = !{i32 7, !"uwtable", i32 1}
!47 = !{i32 7, !"frame-pointer", i32 2}
!48 = !{!"Ubuntu clang version 14.0.0-1ubuntu1.1"}
!49 = distinct !DISubprogram(name: "incrementer", scope: !9, file: !9, line: 20, type: !50, scopeLine: 20, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !52)
!50 = !DISubroutineType(types: !51)
!51 = !{!5, !5}
!52 = !{}
!53 = !DILocalVariable(name: "arg", arg: 1, scope: !49, file: !9, line: 20, type: !5)
!54 = !DILocation(line: 20, column: 25, scope: !49)
!55 = !DILocalVariable(name: "i", scope: !56, file: !9, line: 21, type: !10)
!56 = distinct !DILexicalBlock(scope: !49, file: !9, line: 21, column: 5)
!57 = !DILocation(line: 21, column: 14, scope: !56)
!58 = !DILocation(line: 21, column: 10, scope: !56)
!59 = !DILocation(line: 21, column: 21, scope: !60)
!60 = distinct !DILexicalBlock(scope: !56, file: !9, line: 21, column: 5)
!61 = !DILocation(line: 21, column: 23, scope: !60)
!62 = !DILocation(line: 21, column: 5, scope: !56)
!63 = !DILocation(line: 22, column: 9, scope: !64)
!64 = distinct !DILexicalBlock(scope: !60, file: !9, line: 21, column: 41)
!65 = !DILocation(line: 23, column: 5, scope: !64)
!66 = !DILocation(line: 21, column: 37, scope: !60)
!67 = !DILocation(line: 21, column: 5, scope: !60)
!68 = distinct !{!68, !62, !69, !70}
!69 = !DILocation(line: 23, column: 5, scope: !56)
!70 = !{!"llvm.loop.mustprogress"}
!71 = !DILocation(line: 25, column: 5, scope: !49)
!72 = !DILocation(line: 26, column: 5, scope: !49)
!73 = distinct !DISubprogram(name: "reader", scope: !9, file: !9, line: 29, type: !50, scopeLine: 29, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !52)
!74 = !DILocalVariable(name: "arg", arg: 1, scope: !73, file: !9, line: 29, type: !5)
!75 = !DILocation(line: 29, column: 20, scope: !73)
!76 = !DILocation(line: 31, column: 5, scope: !73)
!77 = !DILocation(line: 31, column: 12, scope: !73)
!78 = !DILocation(line: 31, column: 59, scope: !73)
!79 = distinct !{!79, !76, !80, !70}
!80 = !DILocation(line: 32, column: 9, scope: !73)
!81 = !DILocalVariable(name: "val", scope: !73, file: !9, line: 34, type: !10)
!82 = !DILocation(line: 34, column: 9, scope: !73)
!83 = !DILocation(line: 34, column: 15, scope: !73)
!84 = !DILocation(line: 35, column: 5, scope: !73)
!85 = !DILocation(line: 36, column: 5, scope: !73)
!86 = distinct !DISubprogram(name: "main", scope: !9, file: !9, line: 39, type: !87, scopeLine: 39, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !2, retainedNodes: !52)
!87 = !DISubroutineType(types: !88)
!88 = !{!10}
!89 = !DILocalVariable(name: "threads", scope: !86, file: !9, line: 40, type: !90)
!90 = !DICompositeType(tag: DW_TAG_array_type, baseType: !91, size: 128, elements: !95)
!91 = !DIDerivedType(tag: DW_TAG_typedef, name: "pthread_t", file: !92, line: 44, baseType: !93)
!92 = !DIFile(filename: "/usr/share/genmc10/include/genmc//include/pthread.h", directory: "", checksumkind: CSK_MD5, checksum: "4250a3148c13dc50b0bcc5f9c2df825e")
!93 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_thread_t", file: !13, line: 18, baseType: !94)
!94 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!95 = !{!96}
!96 = !DISubrange(count: 2)
!97 = !DILocation(line: 40, column: 15, scope: !86)
!98 = !DILocalVariable(name: "reader_thread", scope: !86, file: !9, line: 41, type: !91)
!99 = !DILocation(line: 41, column: 15, scope: !86)
!100 = !DILocalVariable(name: "i", scope: !101, file: !9, line: 43, type: !10)
!101 = distinct !DILexicalBlock(scope: !86, file: !9, line: 43, column: 5)
!102 = !DILocation(line: 43, column: 14, scope: !101)
!103 = !DILocation(line: 43, column: 10, scope: !101)
!104 = !DILocation(line: 43, column: 21, scope: !105)
!105 = distinct !DILexicalBlock(scope: !101, file: !9, line: 43, column: 5)
!106 = !DILocation(line: 43, column: 23, scope: !105)
!107 = !DILocation(line: 43, column: 5, scope: !101)
!108 = !DILocation(line: 44, column: 33, scope: !105)
!109 = !DILocation(line: 44, column: 25, scope: !105)
!110 = !{!111}
!111 = distinct !{!111, !112, !"pthread_create: argument 0"}
!112 = distinct !{!112, !"pthread_create"}
!113 = !DILocation(line: 44, column: 9, scope: !105)
!114 = !{!115}
!115 = distinct !{!115, !112, !"pthread_create: argument 1"}
!116 = !{!117}
!117 = distinct !{!117, !112, !"pthread_create: argument 2"}
!118 = !{!111, !115, !117}
!119 = !DILocalVariable(name: "__newthread", arg: 1, scope: !120, file: !92, line: 138, type: !123)
!120 = distinct !DISubprogram(name: "pthread_create", scope: !92, file: !92, line: 138, type: !121, scopeLine: 142, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !2, retainedNodes: !52)
!121 = !DISubroutineType(types: !122)
!122 = !{!10, !123, !125, !133, !134}
!123 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !124)
!124 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !91, size: 64)
!125 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !126)
!126 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !127, size: 64)
!127 = !DIDerivedType(tag: DW_TAG_const_type, baseType: !128)
!128 = !DIDerivedType(tag: DW_TAG_typedef, name: "pthread_attr_t", file: !92, line: 32, baseType: !129)
!129 = !DIDerivedType(tag: DW_TAG_typedef, name: "__VERIFIER_attr_t", file: !13, line: 19, baseType: !130)
!130 = distinct !DICompositeType(tag: DW_TAG_structure_type, file: !13, line: 19, size: 32, elements: !131)
!131 = !{!132}
!132 = !DIDerivedType(tag: DW_TAG_member, name: "__private", scope: !130, file: !13, line: 19, baseType: !10, size: 32)
!133 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !50, size: 64)
!134 = !DIDerivedType(tag: DW_TAG_restrict_type, baseType: !5)
!135 = !DILocation(line: 138, column: 42, scope: !120, inlinedAt: !136)
!136 = distinct !DILocation(line: 44, column: 9, scope: !105)
!137 = !DILocalVariable(name: "__attr", arg: 2, scope: !120, file: !92, line: 139, type: !125)
!138 = !DILocation(line: 139, column: 39, scope: !120, inlinedAt: !136)
!139 = !DILocalVariable(name: "__start_routine", arg: 3, scope: !120, file: !92, line: 140, type: !133)
!140 = !DILocation(line: 140, column: 14, scope: !120, inlinedAt: !136)
!141 = !DILocalVariable(name: "__arg", arg: 4, scope: !120, file: !92, line: 141, type: !134)
!142 = !DILocation(line: 141, column: 23, scope: !120, inlinedAt: !136)
!143 = !DILocation(line: 143, column: 44, scope: !120, inlinedAt: !136)
!144 = !DILocation(line: 143, column: 52, scope: !120, inlinedAt: !136)
!145 = !DILocation(line: 143, column: 69, scope: !120, inlinedAt: !136)
!146 = !DILocation(line: 143, column: 19, scope: !120, inlinedAt: !136)
!147 = !DILocation(line: 143, column: 4, scope: !120, inlinedAt: !136)
!148 = !DILocation(line: 143, column: 17, scope: !120, inlinedAt: !136)
!149 = !DILocation(line: 43, column: 39, scope: !105)
!150 = !DILocation(line: 43, column: 5, scope: !105)
!151 = distinct !{!151, !107, !152, !70}
!152 = !DILocation(line: 44, column: 60, scope: !101)
!153 = !{!154}
!154 = distinct !{!154, !155, !"pthread_create: argument 0"}
!155 = distinct !{!155, !"pthread_create"}
!156 = !DILocation(line: 46, column: 5, scope: !86)
!157 = !{!158}
!158 = distinct !{!158, !155, !"pthread_create: argument 1"}
!159 = !{!160}
!160 = distinct !{!160, !155, !"pthread_create: argument 2"}
!161 = !{!154, !158, !160}
!162 = !DILocation(line: 138, column: 42, scope: !120, inlinedAt: !163)
!163 = distinct !DILocation(line: 46, column: 5, scope: !86)
!164 = !DILocation(line: 139, column: 39, scope: !120, inlinedAt: !163)
!165 = !DILocation(line: 140, column: 14, scope: !120, inlinedAt: !163)
!166 = !DILocation(line: 141, column: 23, scope: !120, inlinedAt: !163)
!167 = !DILocation(line: 143, column: 44, scope: !120, inlinedAt: !163)
!168 = !DILocation(line: 143, column: 52, scope: !120, inlinedAt: !163)
!169 = !DILocation(line: 143, column: 69, scope: !120, inlinedAt: !163)
!170 = !DILocation(line: 143, column: 19, scope: !120, inlinedAt: !163)
!171 = !DILocation(line: 143, column: 4, scope: !120, inlinedAt: !163)
!172 = !DILocation(line: 143, column: 17, scope: !120, inlinedAt: !163)
!173 = !DILocalVariable(name: "i", scope: !174, file: !9, line: 48, type: !10)
!174 = distinct !DILexicalBlock(scope: !86, file: !9, line: 48, column: 5)
!175 = !DILocation(line: 48, column: 14, scope: !174)
!176 = !DILocation(line: 48, column: 10, scope: !174)
!177 = !DILocation(line: 48, column: 21, scope: !178)
!178 = distinct !DILexicalBlock(scope: !174, file: !9, line: 48, column: 5)
!179 = !DILocation(line: 48, column: 23, scope: !178)
!180 = !DILocation(line: 48, column: 5, scope: !174)
!181 = !DILocation(line: 49, column: 30, scope: !178)
!182 = !DILocation(line: 49, column: 22, scope: !178)
!183 = !DILocalVariable(name: "__th", arg: 1, scope: !184, file: !92, line: 158, type: !91)
!184 = distinct !DISubprogram(name: "pthread_join", scope: !92, file: !92, line: 158, type: !185, scopeLine: 159, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !2, retainedNodes: !52)
!185 = !DISubroutineType(types: !186)
!186 = !{!10, !91, !187}
!187 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 64)
!188 = !DILocation(line: 158, column: 28, scope: !184, inlinedAt: !189)
!189 = distinct !DILocation(line: 49, column: 9, scope: !178)
!190 = !DILocalVariable(name: "__thread_return", arg: 2, scope: !184, file: !92, line: 158, type: !187)
!191 = !DILocation(line: 158, column: 41, scope: !184, inlinedAt: !189)
!192 = !DILocalVariable(name: "__retval", scope: !184, file: !92, line: 160, type: !5)
!193 = !DILocation(line: 160, column: 8, scope: !184, inlinedAt: !189)
!194 = !DILocation(line: 160, column: 42, scope: !184, inlinedAt: !189)
!195 = !DILocation(line: 160, column: 19, scope: !184, inlinedAt: !189)
!196 = !DILocation(line: 161, column: 6, scope: !197, inlinedAt: !189)
!197 = distinct !DILexicalBlock(scope: !184, file: !92, line: 161, column: 6)
!198 = !DILocation(line: 161, column: 22, scope: !197, inlinedAt: !189)
!199 = !DILocation(line: 161, column: 6, scope: !184, inlinedAt: !189)
!200 = !DILocation(line: 162, column: 24, scope: !197, inlinedAt: !189)
!201 = !DILocation(line: 162, column: 5, scope: !197, inlinedAt: !189)
!202 = !DILocation(line: 162, column: 22, scope: !197, inlinedAt: !189)
!203 = !DILocation(line: 162, column: 3, scope: !197, inlinedAt: !189)
!204 = !DILocation(line: 49, column: 9, scope: !178)
!205 = !DILocation(line: 48, column: 39, scope: !178)
!206 = !DILocation(line: 48, column: 5, scope: !178)
!207 = distinct !{!207, !180, !208, !70}
!208 = !DILocation(line: 49, column: 38, scope: !174)
!209 = !DILocation(line: 51, column: 18, scope: !86)
!210 = !DILocation(line: 158, column: 28, scope: !184, inlinedAt: !211)
!211 = distinct !DILocation(line: 51, column: 5, scope: !86)
!212 = !DILocation(line: 158, column: 41, scope: !184, inlinedAt: !211)
!213 = !DILocation(line: 160, column: 8, scope: !184, inlinedAt: !211)
!214 = !DILocation(line: 160, column: 42, scope: !184, inlinedAt: !211)
!215 = !DILocation(line: 160, column: 19, scope: !184, inlinedAt: !211)
!216 = !DILocation(line: 161, column: 6, scope: !197, inlinedAt: !211)
!217 = !DILocation(line: 161, column: 22, scope: !197, inlinedAt: !211)
!218 = !DILocation(line: 161, column: 6, scope: !184, inlinedAt: !211)
!219 = !DILocation(line: 162, column: 24, scope: !197, inlinedAt: !211)
!220 = !DILocation(line: 162, column: 5, scope: !197, inlinedAt: !211)
!221 = !DILocation(line: 162, column: 22, scope: !197, inlinedAt: !211)
!222 = !DILocation(line: 162, column: 3, scope: !197, inlinedAt: !211)
!223 = !DILocation(line: 53, column: 5, scope: !86)
